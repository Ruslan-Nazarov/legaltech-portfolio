"""Stage 03 Intellectual Workspace domain service (W14 deepened, W16–W23).

All operations persist to SQLite and publish canonical events:
`skill.revised`, `skill.tested`, `prompt.revised`, `feedback.recorded`,
`discussion.completed`, `interview.completed`, `document.revised`.

AI replies and voice modalities are explicitly simulated (`mode=mock`,
`is_ai=1`) and are never attributed to the human author.
"""

from __future__ import annotations

import difflib
import json
import sqlite3
import uuid
from typing import Any

from .contracts import EventEnvelope, utc_now_iso
from .event_bus import EventBus


def _emit(
    conn: sqlite3.Connection,
    bus: EventBus,
    ev_type: str,
    producer: str,
    object_type: str,
    object_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    env = EventEnvelope(
        type=ev_type,
        producer=producer,
        actor_id="author-demo",
        object_type=object_type,
        object_id=object_id,
        correlation_id=f"{object_type}:{object_id}",
        payload=payload,
        demo_flag=True,
    )
    return bus.publish(conn, env).model_dump()


# --- W14 deepened: Document revisions (substantive vs technical) ---

def revise_document(
    conn: sqlite3.Connection,
    bus: EventBus,
    doc_id: str,
    body_text: str,
    change_kind: str = "substantive",
    change_summary: str = "",
    author: str = "Эксперт №1",
    linked_sources: list[str] | None = None,
) -> dict[str, Any]:
    row = conn.execute("SELECT version_no, title FROM workspace_document WHERE doc_id = ?", (doc_id,)).fetchone()
    if not row:
        raise ValueError(f"Document {doc_id} not found")
    new_ver = int(row["version_no"]) + 1
    now = utc_now_iso()
    conn.execute(
        "UPDATE workspace_document SET body_text = ?, version_no = ?, updated_at = ? WHERE doc_id = ?",
        (body_text, new_ver, now, doc_id),
    )
    conn.execute(
        """
        INSERT INTO document_revision (doc_id, version_no, change_kind, change_summary, author, body_text, linked_sources_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (doc_id, new_ver, change_kind, change_summary or f"{change_kind} edit v{new_ver}", author, body_text, json.dumps(linked_sources or [], ensure_ascii=False), now),
    )
    ev = _emit(
        conn, bus, "document.revised", "W14", "workspace_document", doc_id,
        {"version_no": new_ver, "change_kind": change_kind, "author": author},
    )
    return {"doc_id": doc_id, "version_no": new_ver, "change_kind": change_kind, "event": ev}


# --- W16 / W17: Skills & Prompts versions, diff, approve, export ---

def create_instruction_version(
    conn: sqlite3.Connection,
    bus: EventBus,
    item_id: str,
    body_text: str,
    structure_note: str = "",
    provenance: str = "author",
    author: str = "Эксперт №1",
    approve: bool = False,
) -> dict[str, Any]:
    item = conn.execute("SELECT * FROM instruction_item WHERE item_id = ?", (item_id,)).fetchone()
    if not item:
        raise ValueError(f"Instruction {item_id} not found")

    prev = conn.execute(
        "SELECT version_no, body_text FROM instruction_version WHERE item_id = ? ORDER BY version_no DESC LIMIT 1",
        (item_id,),
    ).fetchone()
    new_ver = int(prev["version_no"]) + 1 if prev else 1
    prev_text = prev["body_text"] if prev else ""
    diff_text = "\n".join(difflib.unified_diff(
        prev_text.splitlines(), body_text.splitlines(),
        fromfile=f"v{new_ver - 1}" if prev else "empty", tofile=f"v{new_ver}", lineterm="",
    )) or "Без текстовых изменений."
    status = "approved" if approve else "draft"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO instruction_version (item_id, version_no, status, structure_note, body_text, provenance, author, diff_text, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (item_id, new_ver, status, structure_note, body_text, provenance, author, diff_text, now),
    )
    if approve:
        conn.execute(
            "UPDATE instruction_item SET approved_version_no = ?, updated_at = ? WHERE item_id = ?",
            (new_ver, now, item_id),
        )
    else:
        conn.execute("UPDATE instruction_item SET updated_at = ? WHERE item_id = ?", (now, item_id))

    ev_type = "skill.revised" if item["item_kind"] == "skill" else "prompt.revised"
    producer = "W16" if item["item_kind"] == "skill" else "W17"
    ev = _emit(
        conn, bus, ev_type, producer, "instruction_item", item_id,
        {"version_no": new_ver, "status": status, "provenance": provenance, "author": author},
    )
    return {
        "item_id": item_id,
        "item_kind": item["item_kind"],
        "version_no": new_ver,
        "status": status,
        "diff_text": diff_text,
        "event": ev,
    }


def export_instruction(conn: sqlite3.Connection, item_id: str) -> dict[str, Any]:
    item = conn.execute("SELECT * FROM instruction_item WHERE item_id = ?", (item_id,)).fetchone()
    if not item:
        raise ValueError(f"Instruction {item_id} not found")
    ver_row = conn.execute(
        "SELECT * FROM instruction_version WHERE item_id = ? ORDER BY version_no DESC LIMIT 1",
        (item_id,),
    ).fetchone()
    md = (
        f"---\nid: {item['item_id']}\nkind: {item['item_kind']}\n"
        f"version: v{ver_row['version_no'] if ver_row else 0}\n"
        f"provenance: {ver_row['provenance'] if ver_row else item['provenance']}\n---\n\n"
        f"# {item['title']}\n\n{ver_row['body_text'] if ver_row else ''}\n"
    )
    return {"item_id": item_id, "markdown": md}


# --- W18: Playground A/B test ---

def run_playground_ab(
    conn: sqlite3.Connection,
    bus: EventBus,
    item_id: str,
    question: str,
    version_a: int,
    version_b: int,
    lawyer_score: str | None = None,
    remarks: str = "",
) -> dict[str, Any]:
    va = conn.execute("SELECT body_text FROM instruction_version WHERE item_id = ? AND version_no = ?", (item_id, version_a)).fetchone()
    vb = conn.execute("SELECT body_text FROM instruction_version WHERE item_id = ? AND version_no = ?", (item_id, version_b)).fetchone()
    if not va or not vb:
        raise ValueError("Requested instruction versions not found")
    out_a = f"[Симуляция LLM · v{version_a}] Ответ на «{question[:60]}»: опора на текст ({len(va['body_text'])} симв.)."
    out_b = f"[Симуляция LLM · v{version_b}] Ответ на «{question[:60]}»: обновлённая опора на текст ({len(vb['body_text'])} симв.)."
    criteria = ["Полнота правового основания", "Учёт оговорок/исключений", "Отсутствие выдумки"]
    run_id = f"PGR-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO playground_run (run_id, item_id, question, version_a, version_b, output_a, output_b, criteria_json, lawyer_score, remarks, mode, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'mock', ?)
        """,
        (run_id, item_id, question, version_a, version_b, out_a, out_b, json.dumps(criteria, ensure_ascii=False), lawyer_score, remarks, now),
    )
    ev = _emit(
        conn, bus, "skill.tested", "W18", "playground_run", run_id,
        {"item_id": item_id, "version_a": version_a, "version_b": version_b, "lawyer_score": lawyer_score, "mode": "mock"},
    )
    return {
        "run_id": run_id,
        "item_id": item_id,
        "version_a": version_a,
        "version_b": version_b,
        "output_a": out_a,
        "output_b": out_b,
        "criteria": criteria,
        "lawyer_score": lawyer_score,
        "remarks": remarks,
        "mode": "mock",
        "event": ev,
    }


# --- W23: Feedback loop ---

def record_feedback_entry(
    conn: sqlite3.Connection,
    bus: EventBus,
    source_role: str,
    target_type: str,
    target_id: str,
    comment: str,
    reaction: str = "accepted",
) -> dict[str, Any]:
    fb_id = f"FBK-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO feedback_entry (fb_id, source_role, target_type, target_id, comment, reaction, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (fb_id, source_role, target_type, target_id, comment, reaction, now),
    )
    ev = _emit(
        conn, bus, "feedback.recorded", "W23", target_type, target_id,
        {"fb_id": fb_id, "source_role": source_role, "reaction": reaction},
    )
    return {"fb_id": fb_id, "reaction": reaction, "event": ev}


# --- W19: Dialogs ---

def post_dialog_message(
    conn: sqlite3.Connection,
    thread_id: str,
    sender_role: str,
    content: str,
    modality: str = "text",
) -> dict[str, Any]:
    now = utc_now_iso()
    if not conn.execute("SELECT thread_id FROM dialog_thread WHERE thread_id = ?", (thread_id,)).fetchone():
        conn.execute(
            "INSERT INTO dialog_thread (thread_id, title, collector_allowed, created_at, updated_at) VALUES (?, ?, 1, ?, ?)",
            (thread_id, f"Диалог {thread_id}", now, now),
        )
    is_ai = 0 if sender_role == "author" else 1
    cur = conn.execute(
        """
        INSERT INTO dialog_message (thread_id, sender_role, is_ai, modality, content, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (thread_id, sender_role, is_ai, modality, content, now),
    )
    conn.execute("UPDATE dialog_thread SET updated_at = ? WHERE thread_id = ?", (now, thread_id))
    return {"msg_id": cur.lastrowid, "thread_id": thread_id, "is_ai": bool(is_ai), "modality": modality}


# --- W20: Structured interviews ---

def create_or_complete_interview(
    conn: sqlite3.Connection,
    bus: EventBus,
    interview_kind: str,
    question_text: str,
    question_basis: str,
    author_answer: str,
    clarification: str = "",
    interpretation: str = "",
    correction: str = "",
    sources: list[str] | None = None,
    confirmed: bool = True,
) -> dict[str, Any]:
    sid = f"INT-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    status = "completed" if confirmed else "open"
    conn.execute(
        """
        INSERT INTO interview_session (
            session_id, interview_kind, question_text, question_basis, sources_json,
            author_answer, clarification, interpretation, correction, confirmed, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            sid, interview_kind, question_text, question_basis, json.dumps(sources or [], ensure_ascii=False),
            author_answer, clarification, interpretation, correction, 1 if confirmed else 0, status, now, now,
        ),
    )
    ev = _emit(
        conn, bus, "interview.completed", "W20", "interview_session", sid,
        {"interview_kind": interview_kind, "confirmed": confirmed},
    )
    return {"session_id": sid, "status": status, "interview_kind": interview_kind, "event": ev}


# --- W22: Surveys ---

def submit_survey(
    conn: sqlite3.Connection,
    profile_id: str,
    specialization: str,
    history_note: str,
    gaps: list[str],
) -> dict[str, Any]:
    sid = f"SRV-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO survey_response (survey_id, profile_id, specialization, history_note, gaps_json, replaces_archive, created_at)
        VALUES (?, ?, ?, ?, ?, 0, ?)
        """,
        (sid, profile_id, specialization, history_note, json.dumps(gaps, ensure_ascii=False), now),
    )
    return {"survey_id": sid, "replaces_archive": False, "note": "Анкета не заменяет архивное исследование."}


# --- W21: Polyphony ---

def add_polyphony_turn(
    conn: sqlite3.Connection,
    session_id: str,
    speaker_id: str,
    speaker_role: str,
    is_ai: bool,
    content: str,
    addressed_to: str = "all",
    modality: str = "text",
    voice_profile: str = "neutral",
) -> dict[str, Any]:
    sess = conn.execute("SELECT status FROM polyphony_session WHERE session_id = ?", (session_id,)).fetchone()
    if not sess:
        raise ValueError(f"Polyphony session {session_id} not found")
    max_ord = conn.execute("SELECT COALESCE(MAX(turn_order), 0) FROM polyphony_turn WHERE session_id = ?", (session_id,)).fetchone()[0]
    order = int(max_ord) + 1
    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO polyphony_turn (session_id, turn_order, speaker_id, speaker_role, is_ai, addressed_to, modality, voice_profile, content, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (session_id, order, speaker_id, speaker_role, 1 if is_ai else 0, addressed_to, modality, voice_profile, content, now),
    )
    conn.execute("UPDATE polyphony_session SET updated_at = ? WHERE session_id = ?", (now, session_id))
    return {"turn_id": cur.lastrowid, "turn_order": order, "speaker_id": speaker_id, "is_ai": is_ai}


def set_polyphony_status(
    conn: sqlite3.Connection,
    bus: EventBus,
    session_id: str,
    status: str,
    saved_arguments: list[str] | None = None,
) -> dict[str, Any]:
    now = utc_now_iso()
    if saved_arguments is not None:
        conn.execute(
            "UPDATE polyphony_session SET status = ?, saved_arguments_json = ?, updated_at = ? WHERE session_id = ?",
            (status, json.dumps(saved_arguments, ensure_ascii=False), now, session_id),
        )
    else:
        conn.execute(
            "UPDATE polyphony_session SET status = ?, updated_at = ? WHERE session_id = ?",
            (status, now, session_id),
        )
    ev = None
    if status == "completed":
        turns_cnt = conn.execute("SELECT COUNT(*) FROM polyphony_turn WHERE session_id = ?", (session_id,)).fetchone()[0]
        ai_roles = conn.execute("SELECT COUNT(DISTINCT speaker_id) FROM polyphony_turn WHERE session_id = ? AND is_ai = 1", (session_id,)).fetchone()[0]
        ev = _emit(
            conn, bus, "discussion.completed", "W21", "polyphony_session", session_id,
            {"turns_count": turns_cnt, "ai_roles_participated": ai_roles},
        )
    return {"session_id": session_id, "status": status, "event": ev}
