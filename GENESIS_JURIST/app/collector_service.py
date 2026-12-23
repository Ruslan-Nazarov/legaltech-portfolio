"""Service layer for Stage 04 Collector & Read-Only Gateway (C01-C15, C18, contracts C16-C20)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from typing import Any

from .contracts import EventEnvelope
from .db import utc_now
from .event_bus import EventBus

ALLOWED_SOURCE_TYPES = (
    "consultation_edit",
    "book_article_note",
    "instruction",
    "interview",
    "survey",
    "dialog",
    "polyphony",
    "feedback",
    "research",
    "factcheck",
    "news",
    "npa",
    "tool_result",
)

PROFESSIONAL_EVENT_KINDS = (
    "discovery",
    "confirmation",
    "refinement",
    "extension",
    "generalization",
    "specialization",
    "transfer",
    "contradiction",
    "shift",
    "retraction",
    "method_discovery",
    "instruction_change",
    "feedback_response",
)

CAUSE_KINDS = (
    "law_change",
    "practice_change",
    "fact_change",
    "method_change",
    "principle_change",
    "error",
    "ai_influence",
    "feedback",
    "gradual_migration",
    "insufficient_data",
)

HYPOTHESIS_STATUSES = (
    "proposed",
    "researching",
    "insufficient_data",
    "interview",
    "confirmed",
    "rejected",
    "revised",
)

KNOWLEDGE_UNIT_KINDS = (
    "position",
    "principle",
    "argument",
    "method",
    "operation",
    "diagnostic_question",
    "condition",
    "exception",
    "generalization",
    "specialization",
    "transfer",
)

# In-memory process counter mirrored into quality reports for Read-Only violation blocks & dedup
_RUNTIME_METRICS: dict[str, int] = {
    "duplicates_prevented": 0,
    "readonly_violations_blocked": 0,
    "unconfirmed_blocked": 0,
}


def _uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:24]


def _emit(
    conn: sqlite3.Connection,
    bus: EventBus,
    event_type: str,
    producer: str,
    object_type: str,
    object_id: str,
    correlation_id: str,
    payload: dict[str, Any],
    idempotency_key: str | None = None,
) -> str:
    env = EventEnvelope(
        type=event_type,
        occurred_at=utc_now(),
        recorded_at=utc_now(),
        producer=producer,
        actor_id="collector-gateway",
        object_type=object_type,
        object_id=object_id,
        correlation_id=correlation_id,
        payload=payload,
        demo_flag=True,
        idempotency_key=idempotency_key,
    )
    receipt = bus.publish(conn, env)
    return receipt.event_id


def _normalize_text(text: str) -> str:
    return " ".join(text.lower().replace("\n", " ").split())


def _classify_source(source_type: str, text: str) -> tuple[str, str, float, str]:
    """Deterministic mock classifier returning (classification, group_key, significance, event_kind)."""
    low = text.lower()
    if any(w in low for w in ("не является публич", "публичный", "пересмотр", "сдвиг")):
        return ("norm_shift_candidate", "mkd_contract_nature", 0.92, "shift")
    if any(w in low for w in ("противореч", "не согласен", "опроверг")):
        return ("contradiction_candidate", "position_conflict", 0.88, "contradiction")
    if any(w in low for w in ("радиатор", "кранов", "шов нормы", "сначала спрашиваем")):
        return ("method_seam_candidate", "diagnostic_method", 0.86, "method_discovery")
    if source_type == "instruction":
        return ("instruction_change", "skills_prompts", 0.78, "instruction_change")
    if source_type == "feedback":
        return ("feedback_signal", "author_feedback", 0.72, "feedback_response")
    if source_type in ("npa", "news", "factcheck"):
        return ("external_legal_signal", "legal_context", 0.80, "refinement")
    if any(w in low for w in ("исключен", "услови")):
        return ("condition_refinement", "conditions_exceptions", 0.75, "refinement")
    return ("knowledge_candidate", source_type, 0.65, "discovery")


def _detect_unit_kind(text: str, source_type: str) -> str:
    low = text.lower()
    if "сначала спрашиваем" in low or "?" in text:
        return "diagnostic_question"
    if "принцип" in low or "добросовестност" in low:
        return "principle"
    if "исключен" in low or "не применяется" in low:
        return "exception"
    if "метод" in low or "алгоритм" in low:
        return "method"
    if "перенос" in low or "межотрасл" in low:
        return "transfer"
    if "обобщ" in low:
        return "generalization"
    if source_type == "consultation_edit":
        return "position"
    return "argument"


def _match_positions(conn: sqlite3.Connection, profile_id: str, normalized_text: str) -> list[str]:
    rows = conn.execute(
        "SELECT position_id, title, all_terms_json FROM position WHERE profile_id = ?",
        (profile_id,),
    ).fetchall()
    matched: list[str] = []
    for r in rows:
        terms = json.loads(r["all_terms_json"] or "[]")
        if any(str(t).lower() in normalized_text for t in terms if t):
            matched.append(r["position_id"])
    return matched


def _infer_cause_kind(text: str, source_type: str) -> str:
    low = text.lower()
    if source_type == "npa" or "новый закон" in low or "изменил" in low:
        return "law_change"
    if "практик" in low or "вс рф" in low or "осс" in low:
        return "practice_change"
    if "метод" in low or "вопрос" in low:
        return "method_change"
    if "принцип" in low or "добросовест" in low:
        return "principle_change"
    if "ошибк" in low:
        return "error"
    if source_type == "feedback":
        return "feedback"
    return "insufficient_data"


def register_source_and_run_pipeline(
    conn: sqlite3.Connection,
    bus: EventBus,
    *,
    profile_id: str,
    source_type: str,
    origin_module: str,
    author_id: str,
    content_ref: str,
    content_text: str,
    provenance: str | None = None,
    version: str = "1",
    sensitivity: str = "synthetic_demo",
    shift_id: str | None = None,
    valid_time: str | None = None,
    recorded_time: str | None = None,
    force_question_text: str | None = None,
    run_full_pipeline: bool = True,
) -> dict[str, Any]:
    """Read-Only source intake with deduplication and optional full C01-C13 pipeline."""
    if source_type not in ALLOWED_SOURCE_TYPES:
        source_type = "book_article_note"

    now = utc_now()
    content_hash = _hash_text(content_text)
    existing = conn.execute(
        """
        SELECT * FROM collector_source
        WHERE origin_module = ? AND content_ref = ? AND content_hash = ?
        """,
        (origin_module, content_ref, content_hash),
    ).fetchone()
    if existing:
        _RUNTIME_METRICS["duplicates_prevented"] += 1
        return {
            "duplicate": True,
            "source": dict(existing),
            "message": "Повторный источник обнаружен по content_hash — новое событие не создано.",
            "events_emitted": [],
        }

    settings = conn.execute(
        "SELECT * FROM collector_settings WHERE profile_id = ?", (profile_id,)
    ).fetchone()
    if settings and settings["paused"]:
        return {
            "paused": True,
            "duplicate": False,
            "message": "Собиратель на паузе — источник не обработан.",
            "events_emitted": [],
        }

    source_id = _uid("SRC")
    prov = provenance or f"gateway:ro:{origin_module}:{content_ref}"
    conn.execute(
        """
        INSERT INTO collector_source (
            source_id, type, origin_module, author_id, created_at, observed_at,
            version, content_ref, content_hash, permissions, sensitivity,
            provenance, demo_flag, enabled, raw_preview, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'readonly', ?, ?, 1, 1, ?, 'discovered')
        """,
        (
            source_id,
            source_type,
            origin_module,
            author_id,
            now,
            now,
            version,
            content_ref,
            content_hash,
            sensitivity,
            prov,
            content_text[:1000],
        ),
    )

    corr_id = f"collector:{source_id}"
    emitted: list[str] = []
    emitted.append("source.discovered")
    _emit(
        conn,
        bus,
        "source.discovered",
        "C01",
        "collector_source",
        source_id,
        corr_id,
        {"source_id": source_id, "type": source_type, "origin_module": origin_module, "permissions": "readonly"},
        idempotency_key=f"source.discovered:{origin_module}:{content_ref}:{content_hash}",
    )

    if not run_full_pipeline:
        return {
            "duplicate": False,
            "source_id": source_id,
            "events_emitted": emitted,
        }

    # C02-C04: Normalize, classify, group, significance, queue
    norm_text = _normalize_text(content_text)
    classification, group_key, significance, event_kind = _classify_source(source_type, content_text)
    obs_id = _uid("OBS")
    conn.execute(
        """
        INSERT INTO collector_observation (
            observation_id, source_id, normalized_text, classification, group_key,
            significance, queue_status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, 'processed', ?, ?)
        """,
        (obs_id, source_id, norm_text, classification, group_key, significance, now, now),
    )
    conn.execute("UPDATE collector_source SET status = 'processed' WHERE source_id = ?", (source_id,))
    emitted.extend(["source.normalized", "source.classified"])
    _emit(conn, bus, "source.normalized", "C03", "collector_observation", obs_id, corr_id, {"source_id": source_id, "observation_id": obs_id})
    _emit(conn, bus, "source.classified", "C04", "collector_observation", obs_id, corr_id, {"classification": classification, "group_key": group_key, "significance": significance})

    # C05-C06: Extract knowledge (ALWAYS unconfirmed!) and match with existing positions
    unit_kind = _detect_unit_kind(content_text, source_type)
    matched_ids = _match_positions(conn, profile_id, norm_text)
    knw_id = _uid("KNW")
    conn.execute(
        """
        INSERT INTO collector_knowledge (
            knowledge_id, observation_id, source_id, unit_kind, title, content,
            conditions_json, matched_position_ids_json, match_context, confirmation_status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'unconfirmed', ?)
        """,
        (
            knw_id,
            obs_id,
            source_id,
            unit_kind,
            f"Кандидат ({unit_kind}): {content_ref}",
            content_text[:800],
            json.dumps(["требует проверки условий и исключений автором"], ensure_ascii=False),
            json.dumps(matched_ids, ensure_ascii=False),
            f"Сопоставлено с {len(matched_ids)} поз. профиля {profile_id}; unconfirmed",
            now,
        ),
    )
    emitted.extend(["knowledge.extracted", "knowledge.matched"])
    _emit(conn, bus, "knowledge.extracted", "C05", "collector_knowledge", knw_id, corr_id, {"unit_kind": unit_kind, "confirmation_status": "unconfirmed"})
    _emit(conn, bus, "knowledge.matched", "C06", "collector_knowledge", knw_id, corr_id, {"matched_position_ids": matched_ids})

    # C09: ProfessionalEvent (compatible with legacy shift_object via shift_id)
    ev_id = _uid("PEV")
    conn.execute(
        """
        INSERT INTO collector_event (
            event_id, event_kind, source_id, knowledge_id, shift_id, profile_id,
            summary, significance, status, valid_time, recorded_time, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'detected', ?, ?, ?)
        """,
        (
            ev_id,
            event_kind,
            source_id,
            knw_id,
            shift_id,
            profile_id,
            f"[{event_kind}] {content_ref}: {content_text[:140]}",
            significance,
            valid_time or now[:10],
            recorded_time or now[:10],
            now,
        ),
    )
    emitted.append("professional_event.detected")
    _emit(conn, bus, "professional_event.detected", "C09", "collector_event", ev_id, corr_id, {"event_kind": event_kind, "shift_id": shift_id, "source_id": source_id})

    # C08 & C10: Research engine (methodological mock using news/factcheck prototypes)
    cause_kind = _infer_cause_kind(content_text, source_type)
    res_id = _uid("RES")
    conn.execute(
        """
        INSERT INTO collector_research (
            research_id, event_id, profile_id, title, sources_json, facts_json, norms_json,
            practice_json, interim_positions_json, alt_causes_json, evidence_json,
            primary_cause, status, prototype_mode, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'started', 'methodology_mock', ?, ?)
        """,
        (
            res_id,
            ev_id,
            profile_id,
            f"Исследование события {ev_id} ({classification})",
            json.dumps([source_id, content_ref], ensure_ascii=False),
            json.dumps([content_text[:240]], ensure_ascii=False),
            json.dumps(["требуется верификация НПА (прототип фактчекера W07)"], ensure_ascii=False),
            json.dumps(["требуется обзор практики (прототип новостника W06)"], ensure_ascii=False),
            json.dumps(matched_ids, ensure_ascii=False),
            json.dumps(list(CAUSE_KINDS[:6]), ensure_ascii=False),
            json.dumps([{"kind": "for", "text": f"Источник {source_id} ({source_type})"}], ensure_ascii=False),
            cause_kind,
            now,
            now,
        ),
    )
    emitted.append("research.started")
    _emit(conn, bus, "research.started", "C08", "collector_research", res_id, corr_id, {"event_id": ev_id, "prototype_mode": "methodology_mock"})

    # C12: Hypothesis with evidence for/against
    hyp_id = _uid("HYP")
    conn.execute(
        """
        INSERT INTO collector_hypothesis (
            hypothesis_id, research_id, event_id, statement, cause_kind,
            evidence_for_json, evidence_against_json, alternatives_json, history_json,
            status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'proposed', ?, ?)
        """,
        (
            hyp_id,
            res_id,
            ev_id,
            f"Предполагаемая причина события ({event_kind}): {cause_kind}. Требует проверки доказательств.",
            cause_kind,
            json.dumps([f"Сигнал из {origin_module} ({content_ref})"], ensure_ascii=False),
            json.dumps(["Подтверждение автора пока отсутствует (status=unconfirmed)"], ensure_ascii=False),
            json.dumps(["law_change", "practice_change", "error", "insufficient_data"], ensure_ascii=False),
            json.dumps([{"at": now, "status": "proposed", "note": "Создана автоматически"}], ensure_ascii=False),
            now,
            now,
        ),
    )
    emitted.extend(["hypothesis.created", "evidence.added"])
    _emit(conn, bus, "hypothesis.created", "C12", "collector_hypothesis", hyp_id, corr_id, {"research_id": res_id, "cause_kind": cause_kind})
    _emit(conn, bus, "evidence.added", "C12", "collector_hypothesis", hyp_id, corr_id, {"side": "for", "source_id": source_id})

    # C13: Question with anti-redundancy check (do not ask if reliably answered already)
    q_text = force_question_text or f"Подтверждаете ли вы квалификацию изменения по {content_ref} и его исключения?"
    already_answered = conn.execute(
        """
        SELECT question_id FROM collector_question
        WHERE profile_id = ? AND status = 'answered' AND lower(question_text) = lower(?)
        LIMIT 1
        """,
        (profile_id, q_text),
    ).fetchone()
    q_id: str | None = None
    if not already_answered:
        q_id = _uid("QUE")
        conn.execute(
            """
            INSERT INTO collector_question (
                question_id, profile_id, event_id, research_id, hypothesis_id,
                question_text, basis, sources_json, priority, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?)
            """,
            (
                q_id,
                profile_id,
                ev_id,
                res_id,
                hyp_id,
                q_text,
                f"Событие {ev_id} требует авторской валидации (не подтверждено автоматически).",
                json.dumps([source_id, content_ref], ensure_ascii=False),
                "high" if significance >= 0.85 else "medium",
                now,
            ),
        )
        emitted.append("collector_question.created")
        _emit(conn, bus, "collector_question.created", "C13", "collector_question", q_id, corr_id, {"event_id": ev_id, "research_id": res_id})

        # Collector-initiated message in floating chat respecting intervention level
        level = settings["intervention_level"] if settings else "queue"
        msg_id = _uid("MSG")
        msg_text = (
            f"Тихая регистрация: {ev_id} ({event_kind})."
            if level == "silent"
            else f"Новый вопрос по {content_ref}: «{q_text}» (исследование {res_id})."
        )
        conn.execute(
            """
            INSERT INTO collector_chat_message (
                message_id, profile_id, sender, content, modality, intervention_level,
                research_id, event_id, question_id, initiated_by, created_at
            ) VALUES (?, ?, 'collector', ?, 'text', ?, ?, ?, ?, 'collector', ?)
            """,
            (msg_id, profile_id, msg_text, level, res_id, ev_id, q_id, now),
        )

    return {
        "duplicate": False,
        "source_id": source_id,
        "observation_id": obs_id,
        "knowledge_id": knw_id,
        "confirmation_status": "unconfirmed",
        "event_id": ev_id,
        "event_kind": event_kind,
        "shift_id": shift_id,
        "research_id": res_id,
        "hypothesis_id": hyp_id,
        "question_id": q_id,
        "question_skipped_as_known": bool(already_answered),
        "events_emitted": emitted,
    }


def answer_question(
    conn: sqlite3.Connection,
    bus: EventBus,
    question_id: str,
    answer_text: str,
) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM collector_question WHERE question_id = ?", (question_id,)).fetchone()
    if not row:
        raise ValueError("Question not found")
    now = utc_now()
    summary = f"Ответ получен ({now[:10]}): {answer_text[:180]}"
    conn.execute(
        """
        UPDATE collector_question
        SET answer_text = ?, result_summary = ?, status = 'answered', answered_at = ?
        WHERE question_id = ?
        """,
        (answer_text, summary, now, question_id),
    )
    if row["hypothesis_id"]:
        hyp = conn.execute(
            "SELECT history_json, evidence_for_json FROM collector_hypothesis WHERE hypothesis_id = ?",
            (row["hypothesis_id"],),
        ).fetchone()
        if hyp:
            hist = json.loads(hyp["history_json"] or "[]")
            ev_for = json.loads(hyp["evidence_for_json"] or "[]")
            hist.append({"at": now, "status": "interview", "note": f"Ответ автора на {question_id}"})
            ev_for.append(f"Ответ автора: {answer_text[:140]}")
            conn.execute(
                """
                UPDATE collector_hypothesis
                SET status = 'interview', history_json = ?, evidence_for_json = ?, updated_at = ?
                WHERE hypothesis_id = ?
                """,
                (json.dumps(hist, ensure_ascii=False), json.dumps(ev_for, ensure_ascii=False), now, row["hypothesis_id"]),
            )
    _emit(
        conn,
        bus,
        "collector_question.answered",
        "C13",
        "collector_question",
        question_id,
        f"collector:{question_id}",
        {"question_id": question_id, "event_id": row["event_id"], "research_id": row["research_id"]},
    )
    updated = conn.execute("SELECT * FROM collector_question WHERE question_id = ?", (question_id,)).fetchone()
    return dict(updated)


def record_blocked_readonly_attempt(source_id: str) -> dict[str, Any]:
    _RUNTIME_METRICS["readonly_violations_blocked"] += 1
    return {
        "blocked": True,
        "source_id": source_id,
        "reason": "Read-Only Gateway: изменение, удаление и публикация исходника запрещены.",
        "total_blocked": _RUNTIME_METRICS["readonly_violations_blocked"],
    }


def add_hypothesis_evidence(
    conn: sqlite3.Connection,
    bus: EventBus,
    hypothesis_id: str,
    side: str,
    text: str,
    new_status: str | None = None,
) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM collector_hypothesis WHERE hypothesis_id = ?", (hypothesis_id,)).fetchone()
    if not row:
        raise ValueError("Hypothesis not found")
    now = utc_now()
    col = "evidence_for_json" if side == "for" else "evidence_against_json"
    items = json.loads(row[col] or "[]")
    items.append(text)
    hist = json.loads(row["history_json"] or "[]")
    status = new_status if new_status in HYPOTHESIS_STATUSES else row["status"]
    hist.append({"at": now, "status": status, "note": f"Добавлено доказательство ({side}): {text[:80]}"})
    conn.execute(
        f"UPDATE collector_hypothesis SET {col} = ?, status = ?, history_json = ?, updated_at = ? WHERE hypothesis_id = ?",
        (json.dumps(items, ensure_ascii=False), status, json.dumps(hist, ensure_ascii=False), now, hypothesis_id),
    )
    _emit(
        conn,
        bus,
        "evidence.added",
        "C12",
        "collector_hypothesis",
        hypothesis_id,
        f"collector:{row['event_id']}",
        {"side": side, "status": status},
    )
    return dict(conn.execute("SELECT * FROM collector_hypothesis WHERE hypothesis_id = ?", (hypothesis_id,)).fetchone())


def run_quality_check(conn: sqlite3.Connection, profile_id: str) -> dict[str, Any]:
    now = utc_now()
    src_cnt = conn.execute("SELECT COUNT(*) AS c FROM collector_source").fetchone()["c"]
    unconf_cnt = conn.execute(
        "SELECT COUNT(*) AS c FROM collector_knowledge WHERE confirmation_status = 'unconfirmed'"
    ).fetchone()["c"]
    contradictions = conn.execute(
        "SELECT COUNT(*) AS c FROM collector_event WHERE event_kind = 'contradiction'"
    ).fetchone()["c"]
    open_q = conn.execute(
        "SELECT COUNT(*) AS c FROM collector_question WHERE status = 'open'"
    ).fetchone()["c"]

    findings = [
        f"Проверено источников Read-Only: {src_cnt}",
        f"Неподтверждённых знаний защищено от авто-утверждения: {unconf_cnt}",
        f"Попыток записи в исходник заблокировано (HTTP 403): {_RUNTIME_METRICS['readonly_violations_blocked']}",
        f"Дубликатов источников отклонено: {_RUNTIME_METRICS['duplicates_prevented']}",
        f"Открытых противоречий: {contradictions}, открытых вопросов: {open_q}",
    ]
    report_id = _uid("QAL")
    score = round(max(0.5, 1.0 - (contradictions * 0.05) - (open_q * 0.02)), 2)
    conn.execute(
        """
        INSERT INTO collector_quality_report (
            report_id, profile_id, checked_sources, duplicates_prevented,
            unconfirmed_blocked, readonly_violations_blocked, open_contradictions,
            open_questions, score, findings_json, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            report_id,
            profile_id,
            src_cnt,
            _RUNTIME_METRICS["duplicates_prevented"],
            unconf_cnt,
            _RUNTIME_METRICS["readonly_violations_blocked"],
            contradictions,
            open_q,
            score,
            json.dumps(findings, ensure_ascii=False),
            now,
        ),
    )
    row = conn.execute("SELECT * FROM collector_quality_report WHERE report_id = ?", (report_id,)).fetchone()
    return dict(row)


def build_c16_c20_contracts() -> dict[str, Any]:
    """Typed interface contracts C16-C20 (completed in Stage 05)."""
    return {
        "stage": "05",
        "contracts": [
            {
                "id": "C16",
                "name": "Обновление модели",
                "status": "implemented",
                "endpoint": "/api/v1/profile/objects",
                "note": "Единая непрерывная модель с разделением origin_kind, confirmation_status и actuality_status; подтверждение автора создаёт новую версию.",
            },
            {
                "id": "C17",
                "name": "Графы собирателя (5 графов)",
                "status": "implemented",
                "endpoint": "/api/v1/profile/graphs",
                "note": "Пять графов (sources, positions, principles, methods_operations, history), отдельных от правовых графов W10.",
            },
            {
                "id": "C18",
                "name": "Качество",
                "status": "implemented",
                "endpoint": "/api/v1/collector/quality",
                "note": "Проверки Read-Only, дедупликации, неподтверждённых знаний, противоречий и вопросов.",
            },
            {
                "id": "C19",
                "name": "Версии объектов и слепка",
                "status": "implemented",
                "endpoint": "/api/v1/profile/snapshots",
                "note": "Append-only история версий profile_object_version и релизы снимков profile_snapshot.",
            },
            {
                "id": "C20",
                "name": "Первичный слепок",
                "status": "implemented",
                "endpoint": "/api/v1/profile/init-tasks",
                "note": "12 параллельных задач первичного снятия и охват источников без ложного абсолютного процента полноты.",
            },
        ],
    }
