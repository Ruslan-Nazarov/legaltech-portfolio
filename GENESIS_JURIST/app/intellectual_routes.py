"""FastAPI APIRouter for Stage 03 intellectual workspace (W14 deepened, W16–W23)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .db import connect
from .event_bus import EventBus
from .intellectual_service import (
    add_polyphony_turn,
    create_instruction_version,
    create_or_complete_interview,
    export_instruction,
    post_dialog_message,
    record_feedback_entry,
    revise_document,
    run_playground_ab,
    set_polyphony_status,
    submit_survey,
)


class ReviseDocReq(BaseModel):
    body_text: str
    change_kind: str = "substantive"
    change_summary: str = ""
    author: str = "Эксперт №1"
    linked_sources: list[str] = Field(default_factory=list)


class InstrVersionReq(BaseModel):
    body_text: str
    structure_note: str = ""
    provenance: str = "author"
    author: str = "Эксперт №1"
    approve: bool = False


class PlaygroundABReq(BaseModel):
    item_id: str
    question: str
    version_a: int
    version_b: int
    lawyer_score: str | None = None
    remarks: str = ""


class FeedbackEntryReq(BaseModel):
    source_role: str = "lawyer_to_ai"
    target_type: str = "skill"
    target_id: str
    comment: str
    reaction: str = "accepted"


class DialogMsgReq(BaseModel):
    sender_role: str = "author"
    content: str
    modality: str = "text"


class InterviewReq(BaseModel):
    interview_kind: str = "primary"
    question_text: str
    question_basis: str
    author_answer: str
    clarification: str = ""
    interpretation: str = ""
    correction: str = ""
    sources: list[str] = Field(default_factory=list)
    confirmed: bool = True


class SurveyReq(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    specialization: str
    history_note: str
    gaps: list[str] = Field(default_factory=list)


class PolyphonyTurnReq(BaseModel):
    speaker_id: str
    speaker_role: str
    is_ai: bool
    content: str
    addressed_to: str = "all"
    modality: str = "text"
    voice_profile: str = "neutral"


class PolyphonyStatusReq(BaseModel):
    status: str = Field(pattern="^(active|paused|completed)$")
    saved_arguments: list[str] | None = None


def build_intellectual_router(db_path: Path, event_bus: EventBus) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["stage03-intellectual"])

    # W14 deepened: document revisions
    @router.post("/authoring/documents/{doc_id}/revise")
    def post_revise_doc(doc_id: str, body: ReviseDocReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            try:
                res = revise_document(
                    conn, event_bus, doc_id, body.body_text, body.change_kind,
                    body.change_summary, body.author, body.linked_sources,
                )
            except ValueError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            conn.commit()
            return res
        finally:
            conn.close()

    @router.get("/authoring/documents/{doc_id}/revisions")
    def get_doc_revisions(doc_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM document_revision WHERE doc_id = ? ORDER BY version_no DESC",
                (doc_id,),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["linked_sources"] = json.loads(d.pop("linked_sources_json"))
                out.append(d)
            return {"doc_id": doc_id, "revisions": out}
        finally:
            conn.close()

    # W16 / W17: instructions (skills & prompts)
    @router.get("/instructions/items")
    def list_instructions() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            items = [dict(r) for r in conn.execute("SELECT * FROM instruction_item ORDER BY item_id").fetchall()]
            for it in items:
                vers = conn.execute(
                    "SELECT * FROM instruction_version WHERE item_id = ? ORDER BY version_no DESC",
                    (it["item_id"],),
                ).fetchall()
                it["versions"] = [dict(v) for v in vers]
            return {"items": items}
        finally:
            conn.close()

    @router.post("/instructions/items/{item_id}/versions")
    def post_instruction_version(item_id: str, body: InstrVersionReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            try:
                res = create_instruction_version(
                    conn, event_bus, item_id, body.body_text, body.structure_note,
                    body.provenance, body.author, body.approve,
                )
            except ValueError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            conn.commit()
            return res
        finally:
            conn.close()

    @router.get("/instructions/items/{item_id}/export")
    def get_instruction_export(item_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            try:
                return export_instruction(conn, item_id)
            except ValueError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    # W18: Playground A/B
    @router.get("/playground/runs")
    def list_playground_runs() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM playground_run ORDER BY created_at DESC LIMIT 30").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["criteria"] = json.loads(d.pop("criteria_json"))
                out.append(d)
            return {"runs": out}
        finally:
            conn.close()

    @router.post("/playground/ab")
    def post_playground_ab(body: PlaygroundABReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            try:
                res = run_playground_ab(
                    conn, event_bus, body.item_id, body.question,
                    body.version_a, body.version_b, body.lawyer_score, body.remarks,
                )
            except ValueError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            conn.commit()
            return res
        finally:
            conn.close()

    # W23: Feedback loop
    @router.get("/feedback/entries")
    def list_feedback_entries() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM feedback_entry ORDER BY created_at DESC LIMIT 50").fetchall()
            return {"entries": [dict(r) for r in rows]}
        finally:
            conn.close()

    @router.post("/feedback/entries")
    def post_feedback_entry(body: FeedbackEntryReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = record_feedback_entry(
                conn, event_bus, body.source_role, body.target_type,
                body.target_id, body.comment, body.reaction,
            )
            conn.commit()
            return res
        finally:
            conn.close()

    # W19: Dialogs
    @router.post("/communication/dialogs/{thread_id}/messages")
    def post_dialog(thread_id: str, body: DialogMsgReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = post_dialog_message(conn, thread_id, body.sender_role, body.content, body.modality)
            conn.commit()
            return res
        finally:
            conn.close()

    @router.get("/communication/dialogs/{thread_id}/messages")
    def get_dialog(thread_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM dialog_message WHERE thread_id = ? ORDER BY msg_id ASC", (thread_id,)).fetchall()
            return {"thread_id": thread_id, "messages": [dict(r) for r in rows]}
        finally:
            conn.close()

    # W20: Interviews
    @router.get("/communication/interviews")
    def list_interviews() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM interview_session ORDER BY created_at DESC LIMIT 30").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["sources"] = json.loads(d.pop("sources_json"))
                d["confirmed"] = bool(d["confirmed"])
                out.append(d)
            return {"interviews": out}
        finally:
            conn.close()

    @router.post("/communication/interviews")
    def post_interview(body: InterviewReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = create_or_complete_interview(
                conn, event_bus, body.interview_kind, body.question_text, body.question_basis,
                body.author_answer, body.clarification, body.interpretation, body.correction,
                body.sources, body.confirmed,
            )
            conn.commit()
            return res
        finally:
            conn.close()

    # W22: Surveys
    @router.get("/communication/surveys")
    def list_surveys() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM survey_response ORDER BY created_at DESC LIMIT 30").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["gaps"] = json.loads(d.pop("gaps_json"))
                d["replaces_archive"] = bool(d["replaces_archive"])
                out.append(d)
            return {"surveys": out}
        finally:
            conn.close()

    @router.post("/communication/surveys")
    def post_survey(body: SurveyReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = submit_survey(conn, body.profile_id, body.specialization, body.history_note, body.gaps)
            conn.commit()
            return res
        finally:
            conn.close()

    # W21: Polyphony
    @router.get("/communication/polyphony")
    def list_polyphony() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            sessions = conn.execute("SELECT * FROM polyphony_session ORDER BY created_at DESC").fetchall()
            out = []
            for s in sessions:
                d = dict(s)
                d["roles"] = json.loads(d.pop("roles_json"))
                d["saved_arguments"] = json.loads(d.pop("saved_arguments_json"))
                turns = conn.execute(
                    "SELECT * FROM polyphony_turn WHERE session_id = ? ORDER BY turn_order ASC",
                    (d["session_id"],),
                ).fetchall()
                d["turns"] = [dict(t) for t in turns]
                out.append(d)
            return {"sessions": out}
        finally:
            conn.close()

    @router.post("/communication/polyphony/{session_id}/turns")
    def post_polyphony_turn(session_id: str, body: PolyphonyTurnReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            try:
                res = add_polyphony_turn(
                    conn, session_id, body.speaker_id, body.speaker_role, body.is_ai,
                    body.content, body.addressed_to, body.modality, body.voice_profile,
                )
            except ValueError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            conn.commit()
            return res
        finally:
            conn.close()

    @router.post("/communication/polyphony/{session_id}/status")
    def post_polyphony_status(session_id: str, body: PolyphonyStatusReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = set_polyphony_status(conn, event_bus, session_id, body.status, body.saved_arguments)
            conn.commit()
            return res
        finally:
            conn.close()

    return router
