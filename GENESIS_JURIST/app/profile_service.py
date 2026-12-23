"""Service layer for Stage 05: Professional Profile, History & 5 Graphs (C16-C20)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from typing import Any

from .contracts import EventEnvelope
from .db import utc_now
from .event_bus import EventBus

OBJECT_KINDS = (
    "knowledge",
    "position",
    "principle",
    "method",
    "operation",
    "diagnostic",
    "worldview",
    "event",
    "history_entry",
)

ORIGIN_KINDS = (
    "author_statement",
    "reconstruction",
    "hypothesis",
    "ai_proposal",
    "joint_result",
    "instruction",
)

CONFIRMATION_STATUSES = (
    "unconfirmed",
    "confirmed",
    "rejected",
    "revised",
    "deferred",
)

ACTUALITY_STATUSES = (
    "current",
    "historical",
    "superseded",
    "under_review",
)

GRAPH_KINDS = (
    "sources",
    "positions",
    "principles",
    "methods_operations",
    "history",
)

GRAPH_LABELS = {
    "sources": "Граф источников",
    "positions": "Граф позиций",
    "principles": "Граф принципов",
    "methods_operations": "Граф методов и операций",
    "history": "Граф исторического развития",
}


def _uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def _emit(
    conn: sqlite3.Connection,
    bus: EventBus,
    event_type: str,
    producer: str,
    object_type: str,
    object_id: str,
    profile_id: str,
    payload: dict[str, Any],
) -> str:
    now = utc_now()
    env = EventEnvelope(
        type=event_type,
        occurred_at=now,
        recorded_at=now,
        producer=producer,
        actor_id="author",
        object_type=object_type,
        object_id=object_id,
        correlation_id=f"profile:{profile_id}:{object_id}",
        payload=payload,
        demo_flag=True,
    )
    return bus.publish(conn, env).event_id


def parse_json_fields(row: dict[str, Any]) -> dict[str, Any]:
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


def create_profile_object(
    conn: sqlite3.Connection,
    bus: EventBus,
    *,
    profile_id: str,
    canonical_key: str,
    object_kind: str,
    title: str,
    summary: str,
    origin_kind: str = "hypothesis",
    domain_area: str = "zhkh_civil",
    payload: dict[str, Any] | None = None,
    source_ref: str | None = None,
    source_created_at: str | None = None,
    emerged_at: str | None = None,
    law_effective_at: str | None = None,
    author_disclosed: bool = False,
    ai_comparison: dict[str, Any] | None = None,
    alt_causes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Create profile object with deduplication by canonical_key and NO auto-confirm of hypotheses."""
    existing = conn.execute(
        "SELECT * FROM profile_object WHERE canonical_key = ?",
        (canonical_key,),
    ).fetchone()
    if existing:
        return {
            "duplicate": True,
            "message": "Объект с таким canonical_key уже существует — дубликат предотвращён.",
            "object": parse_json_fields(dict(existing)),
        }

    if object_kind not in OBJECT_KINDS:
        object_kind = "knowledge"
    if origin_kind not in ORIGIN_KINDS:
        origin_kind = "hypothesis"

    # Strict rule: AI proposals, hypotheses, reconstructions always start unconfirmed
    confirmation_status = "unconfirmed"
    actuality_status = "under_review" if origin_kind in ("hypothesis", "ai_proposal") else "current"
    now = utc_now()
    oid = _uid("PO")
    payload_obj = payload or {}
    ai_cmp = ai_comparison or {}
    causes = alt_causes or []

    conn.execute(
        """
        INSERT INTO profile_object (
            object_id, profile_id, canonical_key, object_kind, domain_area,
            title, summary, payload_json,
            origin_kind, confirmation_status, actuality_status, author_disclosed,
            source_created_at, first_observed_at, emerged_at, law_effective_at,
            observed_at, author_confirmed_at, recorded_at, superseded_at,
            current_version, source_ref, ai_comparison_json, alt_causes_json,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, NULL, 1, ?, ?, ?, ?, ?)
        """,
        (
            oid, profile_id, canonical_key, object_kind, domain_area,
            title, summary, json.dumps(payload_obj, ensure_ascii=False),
            origin_kind, confirmation_status, actuality_status, 1 if author_disclosed else 0,
            source_created_at, now[:10], emerged_at, law_effective_at,
            now[:10], now[:10], source_ref,
            json.dumps(ai_cmp, ensure_ascii=False),
            json.dumps(causes, ensure_ascii=False),
            now, now,
        ),
    )
    conn.execute(
        """
        INSERT INTO profile_object_version (
            object_id, version_no, title, summary, payload_json,
            origin_kind, confirmation_status, actuality_status,
            change_reason, cause_kind, alt_causes_json, source_ref,
            author_confirmed_by, law_effective_at, recorded_at,
            author_confirmed_at, superseded_at, created_at
        ) VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, NULL, NULL, ?)
        """,
        (
            oid, title, summary, json.dumps(payload_obj, ensure_ascii=False),
            origin_kind, confirmation_status, actuality_status,
            "Создание кандидата (ожидает подтверждения автора).",
            causes[0]["cause"] if causes else "insufficient_data",
            json.dumps(causes, ensure_ascii=False),
            source_ref, law_effective_at, now[:10], now,
        ),
    )
    row = conn.execute("SELECT * FROM profile_object WHERE object_id = ?", (oid,)).fetchone()
    return {
        "duplicate": False,
        "auto_confirmed": False,
        "object": parse_json_fields(dict(row)),
    }


def confirm_profile_object(
    conn: sqlite3.Connection,
    bus: EventBus,
    *,
    object_id: str,
    author_id: str = "expert-civil-zhkh",
    new_title: str | None = None,
    new_summary: str | None = None,
    change_reason: str = "Подтверждено автором",
    cause_kind: str = "practice_change",
    alt_causes: list[dict[str, Any]] | None = None,
    law_effective_at: str | None = None,
) -> dict[str, Any]:
    """Explicit author confirmation: creates a new append-only version, marks previous superseded."""
    row = conn.execute("SELECT * FROM profile_object WHERE object_id = ?", (object_id,)).fetchone()
    if not row:
        raise ValueError(f"Profile object not found: {object_id}")

    now = utc_now()
    old_ver = int(row["current_version"])
    new_ver = old_ver + 1
    title = new_title or row["title"]
    summary = new_summary or row["summary"]
    causes_json = json.dumps(alt_causes, ensure_ascii=False) if alt_causes is not None else row["alt_causes_json"]
    eff = law_effective_at if law_effective_at is not None else row["law_effective_at"]

    # Preserve old version as superseded (never delete history!)
    conn.execute(
        """
        UPDATE profile_object_version
        SET actuality_status = 'superseded', superseded_at = ?
        WHERE object_id = ? AND version_no = ?
        """,
        (now[:10], object_id, old_ver),
    )

    # Insert new confirmed version
    conn.execute(
        """
        INSERT INTO profile_object_version (
            object_id, version_no, title, summary, payload_json,
            origin_kind, confirmation_status, actuality_status,
            change_reason, cause_kind, alt_causes_json, source_ref,
            author_confirmed_by, law_effective_at, recorded_at,
            author_confirmed_at, superseded_at, created_at
        ) VALUES (?, ?, ?, ?, ?, 'author_statement', 'confirmed', 'current', ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
        """,
        (
            object_id, new_ver, title, summary, row["payload_json"],
            change_reason, cause_kind, causes_json, row["source_ref"],
            author_id, eff, now[:10], now, now,
        ),
    )

    # Update live pointer on continuous single profile object
    conn.execute(
        """
        UPDATE profile_object
        SET title = ?, summary = ?, origin_kind = 'author_statement',
            confirmation_status = 'confirmed', actuality_status = 'current',
            author_confirmed_at = ?, law_effective_at = ?, alt_causes_json = ?,
            current_version = ?, updated_at = ?
        WHERE object_id = ?
        """,
        (title, summary, now, eff, causes_json, new_ver, now, object_id),
    )

    ev_conf = _emit(
        conn, bus, "knowledge.confirmed", "C16", "profile_object", object_id, row["profile_id"],
        {"object_id": object_id, "old_version": old_ver, "new_version": new_ver, "author_id": author_id, "cause_kind": cause_kind},
    )
    ev_upd = _emit(
        conn, bus, "profile.updated", "C16", "profile", row["profile_id"], row["profile_id"],
        {"object_id": object_id, "new_version": new_ver, "reason": change_reason},
    )

    updated = conn.execute("SELECT * FROM profile_object WHERE object_id = ?", (object_id,)).fetchone()
    versions = conn.execute(
        "SELECT * FROM profile_object_version WHERE object_id = ? ORDER BY version_no DESC",
        (object_id,),
    ).fetchall()
    return {
        "object": parse_json_fields(dict(updated)),
        "versions": [parse_json_fields(dict(v)) for v in versions],
        "events_emitted": ["knowledge.confirmed", "profile.updated"],
        "event_ids": [ev_conf, ev_upd],
    }


def reject_profile_object(
    conn: sqlite3.Connection,
    bus: EventBus,
    *,
    object_id: str,
    author_id: str = "expert-civil-zhkh",
    reason: str = "Отклонено автором",
) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM profile_object WHERE object_id = ?", (object_id,)).fetchone()
    if not row:
        raise ValueError(f"Profile object not found: {object_id}")

    now = utc_now()
    conn.execute(
        """
        UPDATE profile_object
        SET confirmation_status = 'rejected', actuality_status = 'historical',
            superseded_at = ?, updated_at = ?
        WHERE object_id = ?
        """,
        (now[:10], now, object_id),
    )
    conn.execute(
        """
        UPDATE profile_object_version
        SET confirmation_status = 'rejected', actuality_status = 'historical',
            change_reason = ?, superseded_at = ?
        WHERE object_id = ? AND version_no = ?
        """,
        (reason, now[:10], object_id, int(row["current_version"])),
    )
    ev_id = _emit(
        conn, bus, "knowledge.rejected", "C16", "profile_object", object_id, row["profile_id"],
        {"object_id": object_id, "author_id": author_id, "reason": reason},
    )
    updated = conn.execute("SELECT * FROM profile_object WHERE object_id = ?", (object_id,)).fetchone()
    return {
        "object": parse_json_fields(dict(updated)),
        "events_emitted": ["knowledge.rejected"],
        "event_ids": [ev_id],
    }


def release_profile_snapshot(
    conn: sqlite3.Connection,
    bus: EventBus,
    *,
    profile_id: str,
    title: str,
    changelog: str,
    released_by: str = "expert-civil-zhkh",
) -> dict[str, Any]:
    """Release a new snapshot of the single continuous profile (only confirmed objects included)."""
    now = utc_now()
    cnt = conn.execute(
        "SELECT COUNT(*) AS c FROM profile_snapshot WHERE profile_id = ?", (profile_id,)
    ).fetchone()["c"]
    version_label = f"v1.{cnt}"
    snap_id = _uid("SNAP")

    conf_rows = conn.execute(
        "SELECT object_id, current_version FROM profile_object WHERE profile_id = ? AND confirmation_status = 'confirmed'",
        (profile_id,),
    ).fetchall()
    unconf_cnt = conn.execute(
        "SELECT COUNT(*) AS c FROM profile_object WHERE profile_id = ? AND confirmation_status != 'confirmed'",
        (profile_id,),
    ).fetchone()["c"]
    obj_versions = {r["object_id"]: int(r["current_version"]) for r in conf_rows}

    cov = conn.execute(
        "SELECT SUM(connected_count) AS conn_c, SUM(reviewed_count) AS rev_c FROM profile_source_coverage WHERE profile_id = ?",
        (profile_id,),
    ).fetchone()
    coverage_summary = {
        "connected_sources": cov["conn_c"] or 0,
        "reviewed_sources": cov["rev_c"] or 0,
        "note": "Абсолютный процент полноты не вычисляется (недостаточно оснований для абсолютной метрики).",
    }

    conn.execute(
        """
        INSERT INTO profile_snapshot (
            snapshot_id, profile_id, version_label, snapshot_kind, title, changelog,
            confirmed_object_count, unconfirmed_excluded_count, object_versions_json,
            coverage_summary_json, absolute_completeness_pct, released_by, created_at
        ) VALUES (?, ?, ?, 'incremental_release', ?, ?, ?, ?, ?, ?, NULL, ?, ?)
        """,
        (
            snap_id, profile_id, version_label, title, changelog,
            len(conf_rows), unconf_cnt,
            json.dumps(obj_versions, ensure_ascii=False),
            json.dumps(coverage_summary, ensure_ascii=False),
            released_by, now,
        ),
    )
    ev_id = _emit(
        conn, bus, "profile.released", "C19", "profile_snapshot", snap_id, profile_id,
        {
            "snapshot_id": snap_id,
            "version_label": version_label,
            "confirmed_object_count": len(conf_rows),
            "unconfirmed_excluded_count": unconf_cnt,
        },
    )
    row = conn.execute("SELECT * FROM profile_snapshot WHERE snapshot_id = ?", (snap_id,)).fetchone()
    return {
        "snapshot": parse_json_fields(dict(row)),
        "events_emitted": ["profile.released"],
        "event_ids": [ev_id],
    }


def compare_ai_author_texts(before_ai: str, author_edit: str) -> dict[str, Any]:
    """Heuristic mock: do not infer a substantive shift from mere wording/style edits."""
    norm_a = " ".join(before_ai.lower().replace(",", "").replace(".", "").split())
    norm_b = " ".join(author_edit.lower().replace(",", "").replace(".", "").split())
    key_markers = ("не является", "не применяется", "вправе", "обязан", "ст. ", "ч. ", "пп рф", "исключен", "осс")
    markers_a = {m for m in key_markers if m in norm_a}
    markers_b = {m for m in key_markers if m in norm_b}
    substantive = markers_a != markers_b
    return {
        "style_only_change": not substantive,
        "substantive_shift": substantive,
        "added_markers": sorted(markers_b - markers_a),
        "removed_markers": sorted(markers_a - markers_b),
        "comparison_note": (
            "Обнаружено содержательное изменение правовых маркеров — возможен сдвиг позиции."
            if substantive
            else "Только стилистическое изменение — изменение мышления не выводится (style_only_change=true)."
        ),
    }
