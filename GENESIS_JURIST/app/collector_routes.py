"""FastAPI APIRouter for Stage 04 Collector & Read-Only Gateway (C01-C15, C18, contracts C16-C20)."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .collector_service import (
    ALLOWED_SOURCE_TYPES,
    CAUSE_KINDS,
    HYPOTHESIS_STATUSES,
    KNOWLEDGE_UNIT_KINDS,
    PROFESSIONAL_EVENT_KINDS,
    add_hypothesis_evidence,
    answer_question,
    build_c16_c20_contracts,
    record_blocked_readonly_attempt,
    register_source_and_run_pipeline,
    run_quality_check,
)
from .db import connect, utc_now
from .event_bus import EventBus


class SourceIngestReq(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    source_type: str = "consultation_edit"
    origin_module: str = "W01"
    author_id: str = "expert-civil-zhkh"
    content_ref: str
    content_text: str
    provenance: str | None = None
    version: str = "1"
    sensitivity: str = "synthetic_demo"
    shift_id: str | None = None
    valid_time: str | None = None
    recorded_time: str | None = None
    force_question_text: str | None = None
    run_full_pipeline: bool = True


class SourceToggleReq(BaseModel):
    enabled: bool


class SourceMutateReq(BaseModel):
    content_text: str


class AnswerQuestionReq(BaseModel):
    answer_text: str = Field(min_length=1)


class HypothesisEvidenceReq(BaseModel):
    side: str = Field(pattern="^(for|against)$")
    text: str = Field(min_length=1)
    status: str | None = None


class CollectorChatReq(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    content: str = Field(min_length=1)
    modality: str = "text"


class CollectorSettingsReq(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    paused: bool | None = None
    intervention_level: str | None = None
    auto_open: bool | None = None


def _parse_json_fields(row: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in row.items():
        if k.endswith("_json") and isinstance(v, str):
            try:
                out[k[:-5]] = json.loads(v)
            except Exception:
                out[k[:-5]] = v
        else:
            out[k] = v
    return out


def build_collector_router(db_path: Path, event_bus: EventBus) -> APIRouter:
    router = APIRouter(prefix="/api/v1/collector", tags=["collector-v4"])

    @router.get("/overview")
    def collector_overview(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            counts = {
                "sources": conn.execute("SELECT COUNT(*) FROM collector_source").fetchone()[0],
                "observations": conn.execute("SELECT COUNT(*) FROM collector_observation").fetchone()[0],
                "knowledge": conn.execute("SELECT COUNT(*) FROM collector_knowledge").fetchone()[0],
                "events": conn.execute("SELECT COUNT(*) FROM collector_event").fetchone()[0],
                "contradictions": conn.execute(
                    "SELECT COUNT(*) FROM collector_event WHERE event_kind = 'contradiction'"
                ).fetchone()[0],
                "researches": conn.execute("SELECT COUNT(*) FROM collector_research").fetchone()[0],
                "hypotheses": conn.execute("SELECT COUNT(*) FROM collector_hypothesis").fetchone()[0],
                "open_questions": conn.execute(
                    "SELECT COUNT(*) FROM collector_question WHERE status = 'open'"
                ).fetchone()[0],
                "unconfirmed_knowledge": conn.execute(
                    "SELECT COUNT(*) FROM collector_knowledge WHERE confirmation_status = 'unconfirmed'"
                ).fetchone()[0],
            }
            settings = conn.execute(
                "SELECT * FROM collector_settings WHERE profile_id = ?", (profile_id,)
            ).fetchone()
            return {
                "profile_id": profile_id,
                "mode": "read_only_gateway",
                "counts": counts,
                "settings": dict(settings) if settings else {
                    "profile_id": profile_id,
                    "paused": 0,
                    "intervention_level": "queue",
                    "auto_open": 0,
                },
                "enums": {
                    "source_types": list(ALLOWED_SOURCE_TYPES),
                    "event_kinds": list(PROFESSIONAL_EVENT_KINDS),
                    "cause_kinds": list(CAUSE_KINDS),
                    "hypothesis_statuses": list(HYPOTHESIS_STATUSES),
                    "knowledge_unit_kinds": list(KNOWLEDGE_UNIT_KINDS),
                },
            }
        finally:
            conn.close()

    @router.get("/sources")
    def list_sources() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM collector_source ORDER BY observed_at DESC, source_id DESC"
            ).fetchall()
            return {"count": len(rows), "sources": [dict(r) for r in rows]}
        finally:
            conn.close()

    @router.post("/sources/ingest")
    def ingest_source(body: SourceIngestReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = register_source_and_run_pipeline(
                conn,
                event_bus,
                profile_id=body.profile_id,
                source_type=body.source_type,
                origin_module=body.origin_module,
                author_id=body.author_id,
                content_ref=body.content_ref,
                content_text=body.content_text,
                provenance=body.provenance,
                version=body.version,
                sensitivity=body.sensitivity,
                shift_id=body.shift_id,
                valid_time=body.valid_time,
                recorded_time=body.recorded_time,
                force_question_text=body.force_question_text,
                run_full_pipeline=body.run_full_pipeline,
            )
            conn.commit()
            return res
        finally:
            conn.close()

    @router.patch("/sources/{source_id}/enabled")
    def toggle_source(source_id: str, body: SourceToggleReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            row = conn.execute(
                "SELECT source_id FROM collector_source WHERE source_id = ?", (source_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Source not found")
            conn.execute(
                "UPDATE collector_source SET enabled = ? WHERE source_id = ?",
                (1 if body.enabled else 0, source_id),
            )
            conn.commit()
            updated = conn.execute(
                "SELECT * FROM collector_source WHERE source_id = ?", (source_id,)
            ).fetchone()
            return dict(updated)
        finally:
            conn.close()

    @router.put("/sources/{source_id}/content")
    def forbidden_update_source_content(source_id: str, body: SourceMutateReq) -> dict[str, Any]:
        info = record_blocked_readonly_attempt(source_id)
        raise HTTPException(status_code=403, detail=info["reason"])

    @router.delete("/sources/{source_id}")
    def forbidden_delete_source(source_id: str) -> dict[str, Any]:
        info = record_blocked_readonly_attempt(source_id)
        raise HTTPException(status_code=403, detail=info["reason"])

    @router.get("/processing")
    def list_processing() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            obs = conn.execute(
                "SELECT * FROM collector_observation ORDER BY created_at DESC"
            ).fetchall()
            knw = conn.execute(
                "SELECT * FROM collector_knowledge ORDER BY created_at DESC"
            ).fetchall()
            return {
                "observations": [dict(r) for r in obs],
                "knowledge": [_parse_json_fields(dict(r)) for r in knw],
            }
        finally:
            conn.close()

    @router.get("/events")
    def list_events(event_kind: str | None = Query(default=None)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            if event_kind:
                rows = conn.execute(
                    "SELECT * FROM collector_event WHERE event_kind = ? ORDER BY created_at DESC",
                    (event_kind,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM collector_event ORDER BY created_at DESC"
                ).fetchall()
            return {"count": len(rows), "events": [dict(r) for r in rows]}
        finally:
            conn.close()

    @router.get("/researches")
    def list_researches() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM collector_research ORDER BY created_at DESC"
            ).fetchall()
            return {"count": len(rows), "researches": [_parse_json_fields(dict(r)) for r in rows]}
        finally:
            conn.close()

    @router.get("/hypotheses")
    def list_hypotheses() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM collector_hypothesis ORDER BY created_at DESC"
            ).fetchall()
            return {"count": len(rows), "hypotheses": [_parse_json_fields(dict(r)) for r in rows]}
        finally:
            conn.close()

    @router.post("/hypotheses/{hypothesis_id}/evidence")
    def add_evidence(hypothesis_id: str, body: HypothesisEvidenceReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = add_hypothesis_evidence(
                conn, event_bus, hypothesis_id, body.side, body.text, body.status
            )
            conn.commit()
            return _parse_json_fields(res)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.get("/questions")
    def list_questions(status: str | None = Query(default=None)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            if status:
                rows = conn.execute(
                    "SELECT * FROM collector_question WHERE status = ? ORDER BY created_at DESC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM collector_question ORDER BY created_at DESC"
                ).fetchall()
            return {"count": len(rows), "questions": [_parse_json_fields(dict(r)) for r in rows]}
        finally:
            conn.close()

    @router.post("/questions/{question_id}/answer")
    def post_answer_question(question_id: str, body: AnswerQuestionReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = answer_question(conn, event_bus, question_id, body.answer_text)
            conn.commit()
            return _parse_json_fields(res)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.get("/quality")
    def get_quality_report(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            report = run_quality_check(conn, profile_id)
            conn.commit()
            return _parse_json_fields(report)
        finally:
            conn.close()

    @router.get("/contracts/c16-c20")
    def get_contracts_c16_c20() -> dict[str, Any]:
        return build_c16_c20_contracts()

    @router.get("/chat")
    def get_chat(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            msgs = conn.execute(
                "SELECT * FROM collector_chat_message WHERE profile_id = ? ORDER BY created_at ASC",
                (profile_id,),
            ).fetchall()
            settings = conn.execute(
                "SELECT * FROM collector_settings WHERE profile_id = ?", (profile_id,)
            ).fetchone()
            return {
                "messages": [dict(m) for m in msgs],
                "settings": dict(settings) if settings else {
                    "profile_id": profile_id,
                    "paused": 0,
                    "intervention_level": "queue",
                    "auto_open": 0,
                },
            }
        finally:
            conn.close()

    @router.post("/chat")
    def post_chat(body: CollectorChatReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            now = utc_now()
            author_msg_id = f"MSG-{uuid.uuid4().hex[:8].upper()}"
            conn.execute(
                """
                INSERT INTO collector_chat_message (
                    message_id, profile_id, sender, content, modality, intervention_level,
                    initiated_by, created_at
                ) VALUES (?, ?, 'author', ?, ?, 'queue', 'author', ?)
                """,
                (author_msg_id, body.profile_id, body.content, body.modality, now),
            )
            open_q = conn.execute(
                "SELECT question_id, research_id, event_id FROM collector_question WHERE status = 'open' ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
            reply_text = (
                f"Принято (Read-Only шлюз, режим={body.modality}): сообщение зафиксировано. "
                + (
                    f"Есть открытый вопрос {open_q['question_id']} по исследованию {open_q['research_id']}. "
                    if open_q
                    else "Открытых вопросов сейчас нет. "
                )
                + "Изменения в исходные документы не вносятся."
            )
            reply_id = f"MSG-{uuid.uuid4().hex[:8].upper()}"
            conn.execute(
                """
                INSERT INTO collector_chat_message (
                    message_id, profile_id, sender, content, modality, intervention_level,
                    research_id, event_id, question_id, initiated_by, created_at
                ) VALUES (?, ?, 'collector', ?, 'text', 'queue', ?, ?, ?, 'collector', ?)
                """,
                (
                    reply_id,
                    body.profile_id,
                    reply_text,
                    open_q["research_id"] if open_q else None,
                    open_q["event_id"] if open_q else None,
                    open_q["question_id"] if open_q else None,
                    now,
                ),
            )
            conn.commit()
            return {"author_message_id": author_msg_id, "reply_id": reply_id, "reply": reply_text}
        finally:
            conn.close()

    @router.patch("/settings")
    def update_settings(body: CollectorSettingsReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            now = utc_now()
            cur = conn.execute(
                "SELECT * FROM collector_settings WHERE profile_id = ?", (body.profile_id,)
            ).fetchone()
            paused = cur["paused"] if cur else 0
            level = cur["intervention_level"] if cur else "queue"
            auto_open = cur["auto_open"] if cur else 0
            if body.paused is not None:
                paused = 1 if body.paused else 0
            if body.intervention_level in ("silent", "queue", "immediate"):
                level = body.intervention_level
            if body.auto_open is not None:
                auto_open = 1 if body.auto_open else 0
            conn.execute(
                """
                INSERT INTO collector_settings (profile_id, paused, intervention_level, auto_open, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(profile_id) DO UPDATE SET
                    paused = excluded.paused,
                    intervention_level = excluded.intervention_level,
                    auto_open = excluded.auto_open,
                    updated_at = excluded.updated_at
                """,
                (body.profile_id, paused, level, auto_open, now),
            )
            conn.commit()
            return dict(
                conn.execute(
                    "SELECT * FROM collector_settings WHERE profile_id = ?", (body.profile_id,)
                ).fetchone()
            )
        finally:
            conn.close()

    return router
