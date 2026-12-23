"""FastAPI server for GigaLegal_Demo_2026."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .contracts import EventEnvelope
from .db import DEFAULT_DB_PATH, connect, init_db, utc_now
from .event_bus import build_default_event_bus, list_domain_events
from .migrations import list_applied_migrations
from .registry import MOCK_REGISTRY, MODULE_REGISTRY, build_architecture_map, get_module_by_id
from .domain import (
    build_skill_markdown,
    calculate_financials,
    compute_release_diff,
    extract_candidate_from_edit,
    extract_from_interview,
    extract_from_publication,
    matches_applicability,
    render_case_docx,
    run_playground_comparison,
    serialize_event_row,
    serialize_position_row,
    serialize_shift_row,
)
from .mcp_server import TOOLS_SPEC, call_mcp_tool

STATIC_DIR = Path(__file__).resolve().parent / "static"
DEMO_API_KEY = "demo-gigalegal-key"

SCENARIO_MAP: dict[str, dict[str, Any]] = {
    "DEMO-101": {
        "case_id": "DEMO-101",
        "shift_id": "SHIFT-101",
        "profile_id": "expert-civil-zhkh",
        "title": "Договор управления МКД (А → Б)",
        "interview_answer": (
            "Да, условие утверждается ОСС (ст. 162 ЖК РФ), поэтому прежняя оговорка о публичности "
            "(ст. 426 ГК РФ) пересматривается. Применяем свободу договора (ст. 9 ГК РФ) и принцип "
            "добросовестности; связанные позиции отправляем на пересмотр."
        ),
        "test_query": "Является ли договор управления МКД публичным договором по ст. 426 ГК РФ?",
    },
    "DEMO-103": {
        "case_id": "DEMO-103",
        "shift_id": "SHIFT-103",
        "profile_id": "expert-civil-zhkh",
        "title": "Радиатор без кранов (шов нормы)",
        "interview_answer": (
            "Сначала спрашиваем клиента, чей интерес защищаем, был ли акт осмотра и проводилась ли "
            "самовольная замена прибора. Только после этого применяем ст. 14 ГК РФ и п. 6 ПП РФ № 491."
        ),
        "test_query": "Кто отвечает за залив из-за разрыва радиатора отопления без запорных кранов?",
    },
}


class CaseAnswerUpdate(BaseModel):
    lawyer_answer: str


class ExtractEditRequest(BaseModel):
    lawyer_answer: str | None = None


class CalcRequest(BaseModel):
    principal: str = "1500000.00"
    days: int = Field(default=45, ge=1, le=3650)
    annual_rate_pct: str = "21.00"
    penalty_daily_pct: str = "0.10"


class PositionStatusUpdate(BaseModel):
    status: str = Field(pattern="^(pending|confirmed|deferred|rejected|needs_review|superseded)$")
    rule_text: str | None = None
    legal_basis: str | None = None


class InterviewExtractRequest(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    question: str
    answer: str


class PublicationExtractRequest(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    pub_title: str
    excerpt: str


class SimulateNlaRequest(BaseModel):
    target_position_id: str = "POS-001"
    law_title: str = "Проект изменений ПП РФ № 92 (уточнение порядка перерасчёта КР на СОИ)"
    reason: str = "Вступает в силу новая методика расчёта; требуется проверка формулировки позиции и исключений."


class SkillCompileRequest(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    changelog: str = "Актуализация подтверждённых позиций экспертного профиля"


class PlaygroundRequest(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    query: str


class ExternalApplyRequest(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    version: str | None = None
    query: str
    client_name: str = "GigaLegal-API-Client"


class McpCallRequest(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class WalkthroughStartRequest(BaseModel):
    scenario_id: str = "DEMO-101"


class WalkthroughStepRequest(BaseModel):
    scenario_id: str = "DEMO-101"
    step: int = Field(ge=1, le=6)
    interview_answer: str | None = None


def _append_event(
    conn: sqlite3.Connection,
    profile_id: str,
    event_type: str,
    position_id: str | None = None,
    valid_time: str | None = None,
    recorded_time: str | None = None,
    payload: dict[str, Any] | None = None,
    producer: str = "T02",
    correlation_id: str | None = None,
    causation_id: str | None = None,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    now = utc_now()
    payload_obj = payload or {}
    cur = conn.execute(
        """
        INSERT INTO position_event (
            profile_id, position_id, event_type, valid_time, recorded_time, payload_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            profile_id,
            position_id,
            event_type,
            valid_time,
            recorded_time,
            json.dumps(payload_obj, ensure_ascii=False),
            now,
        ),
    )
    # Mirror into durable domain_event bus (Stage 01 contract)
    bus = build_default_event_bus()
    envelope = EventEnvelope(
        type=event_type,
        occurred_at=recorded_time or now,
        recorded_at=now,
        producer=producer,
        actor_id="demo-user",
        object_type="position" if position_id else "profile",
        object_id=position_id or profile_id,
        correlation_id=correlation_id or f"{profile_id}:{payload_obj.get('shift_id', 'session')}",
        causation_id=causation_id,
        payload={**payload_obj, "valid_time": valid_time, "recorded_time": recorded_time},
        demo_flag=True,
        idempotency_key=idempotency_key,
    )
    receipt = bus.publish(conn, envelope)
    return {
        "id": cur.lastrowid,
        "event_id": receipt.event_id,
        "profile_id": profile_id,
        "position_id": position_id,
        "event_type": event_type,
        "valid_time": valid_time,
        "recorded_time": recorded_time,
        "payload": payload_obj,
        "created_at": now,
    }


def _compile_profile_skill(conn: sqlite3.Connection, profile_id: str, changelog: str) -> dict[str, Any]:
    prof = conn.execute("SELECT * FROM profile WHERE profile_id = ?", (profile_id,)).fetchone()
    if not prof:
        raise HTTPException(status_code=404, detail="Profile not found")
    profile = dict(prof)

    rows = conn.execute(
        "SELECT * FROM position WHERE profile_id = ? AND status = 'confirmed' ORDER BY position_id",
        (profile_id,),
    ).fetchall()
    positions = [serialize_position_row(r) for r in rows]

    prev_row = conn.execute(
        "SELECT skill_markdown FROM skill_release WHERE profile_id = ? ORDER BY release_id DESC LIMIT 1",
        (profile_id,),
    ).fetchone()
    prev_md = prev_row["skill_markdown"] if prev_row else None

    rel_cnt = conn.execute(
        "SELECT COUNT(*) AS c FROM skill_release WHERE profile_id = ?",
        (profile_id,),
    ).fetchone()["c"]
    new_version = f"v1.{rel_cnt}"
    md, tokens = build_skill_markdown(profile["title"], new_version, positions)
    diff_text = compute_release_diff(prev_md, md)
    now = utc_now()

    conn.execute(
        """
        INSERT INTO skill_release (
            profile_id, version, position_count, token_estimate, skill_markdown, changelog, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (profile_id, new_version, len(positions), tokens, md, changelog, now),
    )
    conn.execute(
        "UPDATE profile SET current_version = ?, updated_at = ? WHERE profile_id = ?",
        (new_version, now, profile_id),
    )
    conn.execute(
        """
        INSERT INTO audit_event (entity_type, entity_id, action, payload_json, created_at)
        VALUES ('skill', ?, 'compiled_release', ?, ?)
        """,
        (profile_id, json.dumps({"version": new_version, "positions": len(positions)}), now),
    )
    return {
        "profile_id": profile_id,
        "version": new_version,
        "position_count": len(positions),
        "token_estimate": tokens,
        "skill_markdown": md,
        "diff_text": diff_text,
    }


def _apply_external_query(
    conn: sqlite3.Connection,
    profile_id: str,
    query: str,
    client_name: str,
    version: str | None = None,
) -> dict[str, Any]:
    prof = conn.execute("SELECT * FROM profile WHERE profile_id = ?", (profile_id,)).fetchone()
    if not prof:
        raise HTTPException(status_code=404, detail="Profile not found")

    rows = conn.execute(
        "SELECT * FROM position WHERE profile_id = ? AND status = 'confirmed' ORDER BY position_id",
        (profile_id,),
    ).fetchall()
    positions = [serialize_position_row(r) for r in rows]
    matched = [p for p in positions if matches_applicability(p, query)]
    ver = version or prof["current_version"]
    comparison = run_playground_comparison(query, positions, ver)

    now = utc_now()
    conn.execute(
        """
        INSERT INTO api_usage_log (
            client_name, transport, endpoint, profile_id, profile_version,
            matched_positions_json, query_text, created_at
        ) VALUES (?, 'REST', '/api/v1/external/apply', ?, ?, ?, ?, ?)
        """,
        (
            client_name,
            profile_id,
            ver,
            json.dumps([m["position_id"] for m in matched]),
            query,
            now,
        ),
    )

    return {
        "status": "ok",
        "profile_id": profile_id,
        "profile_version": ver,
        "matched_positions": [
            {
                "position_id": m["position_id"],
                "title": m["title"],
                "rule_text": m["rule_text"],
                "legal_basis": m["legal_basis"],
            }
            for m in matched
        ],
        "base_llm_answer": comparison["base_llm_answer"],
        "grounded_response": comparison["expert_llm_answer"],
        "metering": {
            "billable_event": True,
            "client": client_name,
            "timestamp": now,
        },
    }


def _execute_walkthrough_step(
    db_path: Path,
    scenario_id: str,
    step: int,
    interview_answer: str | None = None,
) -> dict[str, Any]:
    if scenario_id not in SCENARIO_MAP:
        raise HTTPException(status_code=400, detail=f"Unknown scenario_id: {scenario_id}")
    meta = SCENARIO_MAP[scenario_id]
    conn = connect(db_path)
    try:
        case_row = conn.execute("SELECT * FROM workplace_case WHERE case_id = ?", (meta["case_id"],)).fetchone()
        shift_row = conn.execute("SELECT * FROM shift_object WHERE shift_id = ?", (meta["shift_id"],)).fetchone()
        if not case_row or not shift_row:
            raise HTTPException(status_code=404, detail="Scenario data not found; reset demo DB.")

        shift = serialize_shift_row(shift_row)
        profile_id = shift["profile_id"]
        now = utc_now()

        if step == 1:
            event = _append_event(
                conn,
                profile_id=profile_id,
                position_id=shift["linked_position_ids"][0] if shift["linked_position_ids"] else None,
                event_type="CONFLICT_DETECTED",
                valid_time=shift["valid_time"],
                recorded_time=shift["recorded_time"],
                payload={
                    "shift_id": shift["shift_id"],
                    "case_id": meta["case_id"],
                    "detector": "simulated_conflict_detector",
                    "summary": "Базовый ответ ИИ расходится с позицией эксперта.",
                },
            )
            conn.execute(
                "UPDATE workplace_case SET lawyer_answer = ?, status = 'reviewed', updated_at = ? WHERE case_id = ?",
                (case_row["suggested_edit"], now, meta["case_id"]),
            )
            conn.commit()
            return {
                "scenario_id": scenario_id,
                "step": 1,
                "step_name": "Данные",
                "headline": "Словили расхождение в кейсе",
                "explanation": (
                    "Локальная рабочая среда зафиксировала правку эксперта поверх черновика базового ИИ. "
                    "В неизменяемый журнал position_event записано событие CONFLICT_DETECTED. "
                    "Авто-детектор расхождения — симуляция."
                ),
                "event": event,
                "data": {
                    "case_id": meta["case_id"],
                    "case_title": case_row["title"],
                    "sanitized_text": case_row["sanitized_text"],
                    "base_ai_answer": case_row["base_ai_answer"],
                    "lawyer_edit": case_row["suggested_edit"],
                    "pii_masked_count": len(json.loads(case_row["pii_findings_json"])),
                },
            }

        if step == 2:
            is_before_act = shift["recorded_time"] < shift["valid_time"]
            temporal_note = (
                "Юрист зафиксировал сдвиг раньше внешнего акта (опережающая практика)."
                if is_before_act
                else "Внешняя норма не менялась — сдвиг произошёл на уровне метода и «шва нормы»."
            )
            event = _append_event(
                conn,
                profile_id=profile_id,
                position_id=shift["linked_position_ids"][0] if shift["linked_position_ids"] else None,
                event_type="BITEMPORAL_CHECKED",
                valid_time=shift["valid_time"],
                recorded_time=shift["recorded_time"],
                payload={
                    "shift_id": shift["shift_id"],
                    "recorded_before_valid": is_before_act,
                    "shift_kind": shift["shift_kind"],
                    "note": temporal_note,
                },
            )
            conn.commit()
            return {
                "scenario_id": scenario_id,
                "step": 2,
                "step_name": "Даты",
                "headline": "Разделили две даты сдвига",
                "explanation": (
                    "Решатель ведёт двухвременной учёт: отдельно хранится дата внешнего акта РФ (valid_time) "
                    "и дата, когда сдвиг зафиксировал юрист (recorded_time). " + temporal_note
                ),
                "event": event,
                "data": {
                    "shift_id": shift["shift_id"],
                    "shift_kind": shift["shift_kind"],
                    "valid_time": shift["valid_time"],
                    "recorded_time": shift["recorded_time"],
                    "recorded_before_valid": is_before_act,
                    "note": temporal_note,
                },
            }

        if step == 3:
            linked_ids = shift["linked_position_ids"]
            placeholders = ",".join("?" for _ in linked_ids) if linked_ids else "''"
            affected_rows = (
                conn.execute(
                    f"SELECT position_id, title, status, legal_basis FROM position WHERE position_id IN ({placeholders})",
                    tuple(linked_ids),
                ).fetchall()
                if linked_ids
                else []
            )
            affected = [dict(r) for r in affected_rows]
            event = _append_event(
                conn,
                profile_id=profile_id,
                position_id=linked_ids[0] if linked_ids else None,
                event_type="SELF_CHECK_DONE",
                valid_time=shift["valid_time"],
                recorded_time=shift["recorded_time"],
                payload={
                    "shift_id": shift["shift_id"],
                    "interrupt_decision": shift["interrupt_decision"],
                    "affected_nodes_count": len(affected),
                    "linked_position_ids": linked_ids,
                },
            )
            conn.execute(
                "UPDATE shift_object SET affected_nodes_count = ?, updated_at = ? WHERE shift_id = ?",
                (len(affected), now, shift["shift_id"]),
            )
            conn.commit()
            return {
                "scenario_id": scenario_id,
                "step": 3,
                "step_name": "Поиск",
                "headline": "Оценили риск и затронутые узлы",
                "explanation": (
                    "Решатель отсеивает 95% фонового шума в silent_log и прерывает эксперта (ask_lawyer) "
                    "только при значимом сдвиге. Найдены связанные позиции, которые потребуют пересмотра."
                ),
                "event": event,
                "data": {
                    "shift_id": shift["shift_id"],
                    "interrupt_decision": shift["interrupt_decision"],
                    "noise_filtered_pct": 95,
                    "affected_nodes_count": len(affected),
                    "affected_positions": affected,
                },
            }

        if step == 4:
            answer_text = (interview_answer or "").strip() or meta["interview_answer"]
            event = _append_event(
                conn,
                profile_id=profile_id,
                position_id=shift["linked_position_ids"][0] if shift["linked_position_ids"] else None,
                event_type="INTERVIEW_CAPTURED",
                valid_time=shift["valid_time"],
                recorded_time=shift["recorded_time"],
                payload={
                    "shift_id": shift["shift_id"],
                    "questions_count": len(shift["diagnostic_questions"]),
                    "answer_preview": answer_text[:140],
                },
            )
            conn.execute(
                "UPDATE shift_object SET status = 'interviewed', interview_answer = ?, updated_at = ? WHERE shift_id = ?",
                (answer_text, now, shift["shift_id"]),
            )
            conn.commit()
            return {
                "scenario_id": scenario_id,
                "step": 4,
                "step_name": "Интервью",
                "headline": "Собрали диагностику до ответа",
                "explanation": (
                    "Юрист зафиксировал оговорку и диагностические вопросы, которые ИИ обязан задавать "
                    "клиенту до финального вывода. Ответ сохранён в объекте сдвига."
                ),
                "event": event,
                "data": {
                    "shift_id": shift["shift_id"],
                    "diagnostic_questions": shift["diagnostic_questions"],
                    "interview_answer": answer_text,
                    "claim": shift["claim"],
                    "ground": shift["ground"],
                    "warrant": shift["warrant"],
                    "rebuttal": shift["rebuttal"],
                },
            }

        if step == 5:
            linked_ids = shift["linked_position_ids"]
            review_reason = (
                f"Связано со сдвигом {shift['shift_id']} ({shift['title']}); "
                f"valid_time={shift['valid_time']}, recorded_time={shift['recorded_time']}."
            )
            for pid in linked_ids:
                conn.execute(
                    """
                    UPDATE position
                    SET status = 'needs_review', review_reason = ?, updated_at = ?
                    WHERE position_id = ?
                    """,
                    (review_reason, now, pid),
                )

            new_pos_id = f"POS-S{shift['shift_id'].split('-')[-1]}"
            cand = extract_candidate_from_edit(
                case_id=meta["case_id"],
                case_title=case_row["title"],
                base_answer=case_row["base_ai_answer"],
                lawyer_answer=case_row["suggested_edit"],
            )
            existing_pos = conn.execute(
                "SELECT position_id FROM position WHERE position_id = ?",
                (new_pos_id,),
            ).fetchone()
            if not existing_pos:
                conn.execute(
                    """
                    INSERT INTO position (
                        position_id, profile_id, title, rule_text, legal_basis,
                        all_terms_json, exclude_terms_json, status, temporal, version,
                        source_channel, source_case_id, diff_summary, review_reason,
                        valid_time, recorded_time, claim, ground, warrant, rebuttal,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'confirmed', 'current', 1, 'workplace_edit', ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_pos_id,
                        profile_id,
                        cand["title"],
                        cand["rule_text"],
                        cand["legal_basis"],
                        json.dumps(cand["all_terms"], ensure_ascii=False),
                        json.dumps(cand["exclude_terms"], ensure_ascii=False),
                        meta["case_id"],
                        cand["diff_summary"],
                        shift["valid_time"],
                        shift["recorded_time"],
                        shift["claim"],
                        shift["ground"],
                        shift["warrant"],
                        shift["rebuttal"],
                        now,
                        now,
                    ),
                )
            else:
                conn.execute(
                    "UPDATE position SET status = 'confirmed', updated_at = ? WHERE position_id = ?",
                    (now, new_pos_id),
                )

            conn.execute(
                "UPDATE shift_object SET status = 'packaged', updated_at = ? WHERE shift_id = ?",
                (now, shift["shift_id"]),
            )
            compiled = _compile_profile_skill(
                conn,
                profile_id=profile_id,
                changelog=f"Упаковка сдвига {shift['shift_id']} ({shift['title']})",
            )
            event = _append_event(
                conn,
                profile_id=profile_id,
                position_id=new_pos_id,
                event_type="SHIFT_PACKAGED",
                valid_time=shift["valid_time"],
                recorded_time=shift["recorded_time"],
                payload={
                    "shift_id": shift["shift_id"],
                    "new_position_id": new_pos_id,
                    "needs_review_ids": linked_ids,
                    "skill_version": compiled["version"],
                },
            )
            conn.commit()
            return {
                "scenario_id": scenario_id,
                "step": 5,
                "step_name": "Упаковка",
                "headline": "Собрали Shift Object и SKILL.md",
                "explanation": (
                    f"Связанные позиции ({', '.join(linked_ids)}) реально переведены в статус needs_review. "
                    f"Сформирована позиция {new_pos_id} и скомпилирован релиз SKILL.md {compiled['version']} с unified diff."
                ),
                "event": event,
                "data": {
                    "shift_id": shift["shift_id"],
                    "new_position_id": new_pos_id,
                    "needs_review_ids": linked_ids,
                    "skill_version": compiled["version"],
                    "token_estimate": compiled["token_estimate"],
                    "diff_text": compiled["diff_text"],
                    "shift_object": {
                        "claim": shift["claim"],
                        "ground": shift["ground"],
                        "warrant": shift["warrant"],
                        "rebuttal": shift["rebuttal"],
                    },
                },
            }

        # Step 6: External API + MCP fetch_shift + RELEASE_PUBLISHED
        rest_payload = _apply_external_query(
            conn,
            profile_id=profile_id,
            query=meta["test_query"],
            client_name="Walkthrough-REST-Client",
        )
        conn.execute(
            "UPDATE shift_object SET status = 'published', updated_at = ? WHERE shift_id = ?",
            (now, shift["shift_id"]),
        )
        event = _append_event(
            conn,
            profile_id=profile_id,
            position_id=f"POS-S{shift['shift_id'].split('-')[-1]}",
            event_type="RELEASE_PUBLISHED",
            valid_time=shift["valid_time"],
            recorded_time=shift["recorded_time"],
            payload={
                "shift_id": shift["shift_id"],
                "profile_version": rest_payload["profile_version"],
                "matched_count": len(rest_payload["matched_positions"]),
                "rest_endpoint": "/api/v1/external/apply",
                "mcp_tool": "fetch_shift",
            },
        )
        conn.commit()

        # Call real MCP tool on the same DB after commit
        mcp_result = call_mcp_tool(
            "fetch_shift",
            {"shift_id": shift["shift_id"]},
            db_path=db_path,
            log_usage=True,
        )

        return {
            "scenario_id": scenario_id,
            "step": 6,
            "step_name": "Результат",
            "headline": "Внешняя платформа получила сдвиг",
            "explanation": (
                "Выполнен реальный вызов REST API (/api/v1/external/apply) и MCP-инструмента fetch_shift. "
                "Ответы языковой модели помечены как симуляция."
            ),
            "event": event,
            "data": {
                "query": meta["test_query"],
                "profile_version": rest_payload["profile_version"],
                "base_llm_answer": rest_payload["base_llm_answer"],
                "expert_llm_answer": rest_payload["grounded_response"],
                "matched_positions": rest_payload["matched_positions"],
                "mcp_shift_status": mcp_result.get("shift", {}).get("status"),
                "mcp_shift_id": mcp_result.get("shift", {}).get("shift_id"),
            },
        }
    finally:
        conn.close()


def create_app(db_path: Path = DEFAULT_DB_PATH) -> FastAPI:
    init_db(db_path)
    app = FastAPI(title="GigaLegal_Demo_2026", version="2.0.0-demo")

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(str(STATIC_DIR / "index.html"))

    @app.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "mode": "synthetic_demo"}

    @app.post("/api/v1/demo/reset")
    def reset_demo() -> dict[str, str]:
        init_db(db_path, force_reset=True)
        return {"status": "reset_ok"}

    @app.get("/api/v1/state")
    def get_full_state(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            profiles = [dict(r) for r in conn.execute("SELECT * FROM profile ORDER BY profile_id").fetchall()]
            active_profile = next((p for p in profiles if p["profile_id"] == profile_id), profiles[0])

            cases_rows = conn.execute("SELECT * FROM workplace_case ORDER BY case_id").fetchall()
            cases = []
            for r in cases_rows:
                d = dict(r)
                d["pii_findings"] = json.loads(d.pop("pii_findings_json"))
                d["references"] = json.loads(d.pop("references_json"))
                d["calc_defaults"] = json.loads(d.pop("calc_defaults_json"))
                cases.append(d)

            pos_rows = conn.execute(
                "SELECT * FROM position WHERE profile_id = ? ORDER BY created_at DESC, position_id",
                (active_profile["profile_id"],),
            ).fetchall()
            positions = [serialize_position_row(r) for r in pos_rows]

            shift_rows = conn.execute(
                "SELECT * FROM shift_object WHERE profile_id = ? ORDER BY shift_id",
                (active_profile["profile_id"],),
            ).fetchall()
            shifts = [serialize_shift_row(r) for r in shift_rows]

            event_rows = conn.execute(
                "SELECT * FROM position_event ORDER BY id DESC LIMIT 40"
            ).fetchall()
            position_events = [serialize_event_row(r) for r in event_rows]

            releases = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM skill_release WHERE profile_id = ? ORDER BY release_id DESC",
                    (active_profile["profile_id"],),
                ).fetchall()
            ]
            for idx, rel in enumerate(releases):
                prev_md = releases[idx + 1]["skill_markdown"] if idx + 1 < len(releases) else None
                rel["diff_text"] = compute_release_diff(prev_md, rel["skill_markdown"])

            audit = [
                dict(r)
                for r in conn.execute("SELECT * FROM audit_event ORDER BY event_id DESC LIMIT 25").fetchall()
            ]
            api_logs = [
                dict(r)
                for r in conn.execute("SELECT * FROM api_usage_log ORDER BY log_id DESC LIMIT 25").fetchall()
            ]
            return {
                "profile": active_profile,
                "profiles": profiles,
                "cases": cases,
                "positions": positions,
                "shifts": shifts,
                "position_events": position_events,
                "releases": releases,
                "audit_events": audit,
                "api_usage_logs": api_logs,
                "mcp_tools": TOOLS_SPEC,
                "scenarios": [
                    {"id": k, "title": v["title"], "shift_id": v["shift_id"]}
                    for k, v in SCENARIO_MAP.items()
                ],
            }
        finally:
            conn.close()

    # --- Walkthrough API (6 steps) ---
    @app.post("/api/v1/walkthrough/start")
    def walkthrough_start(body: WalkthroughStartRequest) -> dict[str, Any]:
        if body.scenario_id not in SCENARIO_MAP:
            raise HTTPException(status_code=400, detail=f"Unknown scenario_id: {body.scenario_id}")
        init_db(db_path, force_reset=True)
        return _execute_walkthrough_step(db_path, body.scenario_id, 1)

    @app.post("/api/v1/walkthrough/step")
    def walkthrough_step(body: WalkthroughStepRequest) -> dict[str, Any]:
        return _execute_walkthrough_step(
            db_path,
            body.scenario_id,
            body.step,
            interview_answer=body.interview_answer,
        )

    @app.get("/api/v1/shifts")
    def list_shifts(profile_id: str | None = Query(default=None)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            if profile_id:
                rows = conn.execute(
                    "SELECT * FROM shift_object WHERE profile_id = ? ORDER BY shift_id",
                    (profile_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM shift_object ORDER BY shift_id").fetchall()
            return {"shifts": [serialize_shift_row(r) for r in rows]}
        finally:
            conn.close()

    @app.get("/api/v1/events")
    def list_position_events(limit: int = Query(default=50, ge=1, le=200)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM position_event ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return {"events": [serialize_event_row(r) for r in rows]}
        finally:
            conn.close()

    # --- Workplace ---
    @app.post("/api/v1/cases/{case_id}/answer")
    def save_case_answer(case_id: str, body: CaseAnswerUpdate) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            row = conn.execute("SELECT case_id FROM workplace_case WHERE case_id = ?", (case_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Case not found")
            now = utc_now()
            conn.execute(
                "UPDATE workplace_case SET lawyer_answer = ?, updated_at = ? WHERE case_id = ?",
                (body.lawyer_answer, now, case_id),
            )
            conn.commit()
            return {"case_id": case_id, "updated_at": now}
        finally:
            conn.close()

    @app.get("/api/v1/cases/{case_id}/docx")
    def export_case_docx(case_id: str) -> Response:
        conn = connect(db_path)
        try:
            row = conn.execute("SELECT * FROM workplace_case WHERE case_id = ?", (case_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Case not found")
            refs = json.loads(row["references_json"])
            content = render_case_docx(dict(row), refs)
            return Response(
                content=content,
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f'attachment; filename="{case_id}-demo.docx"'},
            )
        finally:
            conn.close()

    @app.post("/api/v1/cases/{case_id}/extract-position")
    def extract_position(case_id: str, body: ExtractEditRequest) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            row = conn.execute("SELECT * FROM workplace_case WHERE case_id = ?", (case_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Case not found")

            lawyer_answer = body.lawyer_answer if body.lawyer_answer is not None else row["lawyer_answer"]
            now = utc_now()
            if body.lawyer_answer is not None:
                conn.execute(
                    "UPDATE workplace_case SET lawyer_answer = ?, status = 'reviewed', updated_at = ? WHERE case_id = ?",
                    (lawyer_answer, now, case_id),
                )

            candidate = extract_candidate_from_edit(
                case_id=case_id,
                case_title=row["title"],
                base_answer=row["base_ai_answer"],
                lawyer_answer=lawyer_answer,
            )

            existing = conn.execute(
                "SELECT position_id FROM position WHERE source_case_id = ? AND status = 'pending'",
                (case_id,),
            ).fetchone()
            if existing:
                pos_id = existing["position_id"]
                conn.execute(
                    """
                    UPDATE position SET title = ?, rule_text = ?, legal_basis = ?,
                        all_terms_json = ?, exclude_terms_json = ?, diff_summary = ?, updated_at = ?
                    WHERE position_id = ?
                    """,
                    (
                        candidate["title"],
                        candidate["rule_text"],
                        candidate["legal_basis"],
                        json.dumps(candidate["all_terms"], ensure_ascii=False),
                        json.dumps(candidate["exclude_terms"], ensure_ascii=False),
                        candidate["diff_summary"],
                        now,
                        pos_id,
                    ),
                )
            else:
                cnt = conn.execute("SELECT COUNT(*) AS c FROM position").fetchone()["c"]
                pos_id = f"POS-{cnt + 1:03d}"
                conn.execute(
                    """
                    INSERT INTO position (
                        position_id, profile_id, title, rule_text, legal_basis,
                        all_terms_json, exclude_terms_json, status, temporal, version,
                        source_channel, source_case_id, diff_summary, review_reason,
                        claim, ground, warrant, rebuttal, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', 'current', 1, 'workplace_edit', ?, ?, NULL, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pos_id,
                        row["profile_id"],
                        candidate["title"],
                        candidate["rule_text"],
                        candidate["legal_basis"],
                        json.dumps(candidate["all_terms"], ensure_ascii=False),
                        json.dumps(candidate["exclude_terms"], ensure_ascii=False),
                        case_id,
                        candidate["diff_summary"],
                        candidate.get("claim"),
                        candidate.get("ground"),
                        candidate.get("warrant"),
                        candidate.get("rebuttal"),
                        now,
                        now,
                    ),
                )

            _append_event(
                conn,
                profile_id=row["profile_id"],
                position_id=pos_id,
                event_type="CONFLICT_DETECTED",
                payload={"case_id": case_id, "channel": "workplace_edit"},
            )
            conn.execute(
                """
                INSERT INTO audit_event (entity_type, entity_id, action, payload_json, created_at)
                VALUES ('position', ?, 'extracted_from_workplace_edit', ?, ?)
                """,
                (pos_id, json.dumps({"case_id": case_id}, ensure_ascii=False), now),
            )
            conn.commit()
            return {"position_id": pos_id, "profile_id": row["profile_id"], "candidate": candidate}
        finally:
            conn.close()

    @app.post("/api/v1/calculate")
    def run_calc(body: CalcRequest) -> dict[str, str]:
        return calculate_financials(
            principal_str=body.principal,
            days=body.days,
            annual_rate_pct_str=body.annual_rate_pct,
            penalty_daily_pct_str=body.penalty_daily_pct,
        )

    # --- Solver / Positions ---
    @app.post("/api/v1/positions/from-interview")
    def create_from_interview(body: InterviewExtractRequest) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            now = utc_now()
            data = extract_from_interview(body.question, body.answer)
            cnt = conn.execute("SELECT COUNT(*) AS c FROM position").fetchone()["c"]
            pos_id = f"POS-{cnt + 1:03d}"
            conn.execute(
                """
                INSERT INTO position (
                    position_id, profile_id, title, rule_text, legal_basis,
                    all_terms_json, exclude_terms_json, status, temporal, version,
                    source_channel, source_case_id, diff_summary, review_reason, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', 'current', 1, 'interview', NULL, ?, NULL, ?, ?)
                """,
                (
                    pos_id,
                    body.profile_id,
                    data["title"],
                    data["rule_text"],
                    data["legal_basis"],
                    json.dumps(data["all_terms"], ensure_ascii=False),
                    json.dumps(data["exclude_terms"], ensure_ascii=False),
                    data["diff_summary"],
                    now,
                    now,
                ),
            )
            _append_event(
                conn,
                profile_id=body.profile_id,
                position_id=pos_id,
                event_type="INTERVIEW_CAPTURED",
                payload={"question": body.question},
            )
            conn.execute(
                """
                INSERT INTO audit_event (entity_type, entity_id, action, payload_json, created_at)
                VALUES ('position', ?, 'extracted_from_interview', ?, ?)
                """,
                (pos_id, json.dumps({"profile_id": body.profile_id}), now),
            )
            conn.commit()
            return {"position_id": pos_id, "source_channel": "interview"}
        finally:
            conn.close()

    @app.post("/api/v1/positions/from-publication")
    def create_from_publication(body: PublicationExtractRequest) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            now = utc_now()
            data = extract_from_publication(body.pub_title, body.excerpt)
            cnt = conn.execute("SELECT COUNT(*) AS c FROM position").fetchone()["c"]
            pos_id = f"POS-{cnt + 1:03d}"
            conn.execute(
                """
                INSERT INTO position (
                    position_id, profile_id, title, rule_text, legal_basis,
                    all_terms_json, exclude_terms_json, status, temporal, version,
                    source_channel, source_case_id, diff_summary, review_reason, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', 'current', 1, 'publication', NULL, ?, NULL, ?, ?)
                """,
                (
                    pos_id,
                    body.profile_id,
                    data["title"],
                    data["rule_text"],
                    data["legal_basis"],
                    json.dumps(data["all_terms"], ensure_ascii=False),
                    json.dumps(data["exclude_terms"], ensure_ascii=False),
                    data["diff_summary"],
                    now,
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO audit_event (entity_type, entity_id, action, payload_json, created_at)
                VALUES ('position', ?, 'extracted_from_publication', ?, ?)
                """,
                (pos_id, json.dumps({"profile_id": body.profile_id}), now),
            )
            conn.commit()
            return {"position_id": pos_id, "source_channel": "publication"}
        finally:
            conn.close()

    @app.post("/api/v1/positions/{position_id}/status")
    def update_position_status(position_id: str, body: PositionStatusUpdate) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            row = conn.execute("SELECT * FROM position WHERE position_id = ?", (position_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Position not found")
            now = utc_now()
            new_ver = row["version"] + 1 if body.status == "confirmed" else row["version"]
            new_rule = body.rule_text if body.rule_text is not None else row["rule_text"]
            new_basis = body.legal_basis if body.legal_basis is not None else row["legal_basis"]
            review_reason = None if body.status == "confirmed" else row["review_reason"]

            conn.execute(
                """
                UPDATE position
                SET status = ?, rule_text = ?, legal_basis = ?, version = ?, review_reason = ?, updated_at = ?
                WHERE position_id = ?
                """,
                (body.status, new_rule, new_basis, new_ver, review_reason, now, position_id),
            )
            conn.execute(
                """
                INSERT INTO audit_event (entity_type, entity_id, action, payload_json, created_at)
                VALUES ('position', ?, ?, ?, ?)
                """,
                (position_id, f"status_{body.status}", json.dumps({"version": new_ver}), now),
            )
            conn.commit()
            return {"position_id": position_id, "status": body.status, "version": new_ver}
        finally:
            conn.close()

    @app.post("/api/v1/monitor/simulate-nla")
    def simulate_nla_change(body: SimulateNlaRequest) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            row = conn.execute("SELECT * FROM position WHERE position_id = ?", (body.target_position_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Target position not found")
            now = utc_now()
            reason = f"[{body.law_title}] {body.reason}"
            conn.execute(
                "UPDATE position SET status = 'needs_review', review_reason = ?, updated_at = ? WHERE position_id = ?",
                (reason, now, body.target_position_id),
            )
            _append_event(
                conn,
                profile_id=row["profile_id"],
                position_id=body.target_position_id,
                event_type="CONFLICT_DETECTED",
                payload={"law": body.law_title, "simulated": True},
            )
            conn.execute(
                """
                INSERT INTO audit_event (entity_type, entity_id, action, payload_json, created_at)
                VALUES ('monitor', ?, 'nla_change_flagged', ?, ?)
                """,
                (body.target_position_id, json.dumps({"law": body.law_title}, ensure_ascii=False), now),
            )
            conn.commit()
            return {"position_id": body.target_position_id, "status": "needs_review", "review_reason": reason}
        finally:
            conn.close()

    # --- Skill & Playground ---
    @app.post("/api/v1/skills/compile")
    def compile_skill(body: SkillCompileRequest) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            result = _compile_profile_skill(conn, body.profile_id, body.changelog)
            conn.commit()
            return result
        finally:
            conn.close()

    @app.post("/api/v1/playground/compare")
    def playground_compare(body: PlaygroundRequest) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            profile = conn.execute(
                "SELECT current_version FROM profile WHERE profile_id = ?",
                (body.profile_id,),
            ).fetchone()
            if not profile:
                raise HTTPException(status_code=404, detail="Profile not found")
            rows = conn.execute(
                "SELECT * FROM position WHERE profile_id = ? AND status = 'confirmed' ORDER BY position_id",
                (body.profile_id,),
            ).fetchall()
            positions = [serialize_position_row(r) for r in rows]
            return run_playground_comparison(
                query=body.query,
                confirmed_positions=positions,
                profile_version=profile["current_version"],
            )
        finally:
            conn.close()

    # --- External REST API & MCP ---
    @app.get("/api/v1/external/profiles")
    def external_list_profiles(x_api_key: str | None = Header(default=None)) -> dict[str, Any]:
        if not x_api_key or x_api_key.strip() != DEMO_API_KEY:
            raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header")
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM profile ORDER BY profile_id").fetchall()
            return {
                "auth_mode": "demo_api_key",
                "api_key_accepted": True,
                "profiles": [dict(r) for r in rows],
            }
        finally:
            conn.close()

    @app.post("/api/v1/external/apply")
    def external_apply_profile(
        body: ExternalApplyRequest,
        x_api_key: str | None = Header(default=None),
    ) -> JSONResponse:
        if not x_api_key or x_api_key.strip() != DEMO_API_KEY:
            raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header")

        conn = connect(db_path)
        try:
            payload = _apply_external_query(
                conn,
                profile_id=body.profile_id,
                query=body.query,
                client_name=body.client_name,
                version=body.version,
            )
            conn.commit()
            return JSONResponse(payload)
        finally:
            conn.close()

    @app.post("/api/v1/mcp/call")
    def invoke_mcp_from_ui(body: McpCallRequest) -> dict[str, Any]:
        result = call_mcp_tool(body.tool_name, body.arguments, db_path=db_path, log_usage=True)
        return {"tool_name": body.tool_name, "arguments": body.arguments, "result": result}

    # --- Stage 01: Architecture Registry, Map, Mocks, Migrations, Event Bus ---
    event_bus = build_default_event_bus()

    # --- Stage 02: Workplace modules (W01–W15, W24–W26) ---
    from .workplace_routes import build_workplace_router

    app.include_router(build_workplace_router(db_path, event_bus))

    # --- Stage 03: Intellectual workspace (W14 deepened, W16–W23) ---
    from .intellectual_routes import build_intellectual_router

    app.include_router(build_intellectual_router(db_path, event_bus))

    from .collector_routes import build_collector_router
    app.include_router(build_collector_router(db_path, event_bus))

    from .profile_routes import build_profile_router
    app.include_router(build_profile_router(db_path, event_bus))

    from .output_routes import build_output_router
    app.include_router(build_output_router(db_path, event_bus))

    # --- Stage 07: Demo Engine (OVERVIEW + D01–D12) ---
    from .demo_routes import build_demo_router
    app.include_router(build_demo_router(db_path, event_bus))

    @app.get("/api/v1/architecture/registry")
    def architecture_registry(
        contour: str | None = Query(default=None),
        area: str | None = Query(default=None),
        status: str | None = Query(default=None),
    ) -> dict[str, Any]:
        items = MODULE_REGISTRY
        if contour:
            items = [m for m in items if m.contour.value == contour]
        if area:
            items = [m for m in items if m.area.value == area]
        if status:
            items = [m for m in items if m.status.value == status]
        return {
            "total": len(items),
            "modules": [m.model_dump() for m in items],
        }

    @app.get("/api/v1/architecture/registry/{module_id}")
    def architecture_module_detail(module_id: str) -> dict[str, Any]:
        entry = get_module_by_id(module_id.upper())
        if not entry:
            raise HTTPException(status_code=404, detail=f"Module {module_id} not found")
        return entry.model_dump()

    @app.get("/api/v1/architecture/map")
    def architecture_map() -> dict[str, Any]:
        return build_architecture_map()

    @app.get("/api/v1/architecture/mocks")
    def architecture_mocks() -> dict[str, Any]:
        return {"total": len(MOCK_REGISTRY), "mocks": [m.model_dump() for m in MOCK_REGISTRY]}

    @app.get("/api/v1/architecture/migrations")
    def architecture_migrations() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
            fk_enabled = bool(conn.execute("PRAGMA foreign_keys").fetchone()[0])
            meta_rows = conn.execute("SELECT key, value, updated_at FROM demo_synthetic_meta").fetchall()
            return {
                "journal_mode": journal_mode,
                "foreign_keys": fk_enabled,
                "migrations": list_applied_migrations(conn),
                "synthetic_meta": [dict(r) for r in meta_rows],
            }
        finally:
            conn.close()

    @app.get("/api/v1/architecture/security")
    def architecture_security() -> dict[str, Any]:
        return {
            "data_mode": "synthetic_demo_only",
            "client_archives_connected": False,
            "collector_write_to_workplace": False,
            "external_api_auth": "X-API-Key header required (401 on missing/invalid)",
            "mcp_mode": "read_only_stdio_or_ui_proxy",
            "pii_boundary": "sanitized_text exported; raw_text excluded from external API/DOCX",
        }

    @app.get("/api/v1/domain-events")
    def get_domain_events(
        limit: int = Query(default=50, ge=1, le=200),
        correlation_id: str | None = Query(default=None),
    ) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            events = list_domain_events(conn, limit=limit, correlation_id=correlation_id)
            return {"count": len(events), "events": events}
        finally:
            conn.close()

    @app.post("/api/v1/domain-events/publish")
    def publish_domain_event(body: EventEnvelope) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            receipt = event_bus.publish(conn, body)
            conn.commit()
            return receipt.model_dump()
        finally:
            conn.close()

    return app
