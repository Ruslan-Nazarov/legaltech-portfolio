"""FastAPI APIRouter for Stage 02 workplace modules (W01–W15, W24–W26)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .db import connect
from .event_bus import EventBus
from .workplace_service import (
    add_feedback,
    compare_legal_editions,
    create_finding,
    create_research_task,
    ingest_news_article,
    parse_situation,
    register_law_change,
    run_buffer_cleanup,
    run_calculator,
    run_factcheck,
    save_case_version,
    save_workspace_document,
    verify_references,
)


class CaseVersionReq(BaseModel):
    answer_text: str
    change_note: str = ""


class FeedbackReq(BaseModel):
    case_id: str | None = None
    target_type: str = "case"
    target_id: str
    source: str = "author-demo"
    comment: str


class ParseReq(BaseModel):
    case_id: str | None = None
    input_text: str


class ResearchReq(BaseModel):
    case_id: str | None = None
    source_type: str = "manual"
    source_id: str | None = None
    problem: str
    hypotheses: list[str] | None = None
    evidence: list[str] | None = None
    alternatives: list[str] | None = None
    conclusion: str = ""


class VerifyReq(BaseModel):
    case_id: str | None = None
    references: list[str]


class NewsReq(BaseModel):
    title: str
    source_name: str = "Синтетический вестник"
    branch: str = "ЖКХ"
    summary: str
    importance: str = "medium"
    claim_to_check: str | None = None
    linked_case_id: str | None = None


class FactcheckReq(BaseModel):
    article_id: str | None = None
    material_title: str
    claims: list[str] = Field(default_factory=list)
    primary_sources: list[str] | None = None


class LawChangeReq(BaseModel):
    doc_id: str | None = None
    title: str
    effective_date: str = "2027-01-01"
    transitional_note: str = "Переходный период требует проверки старых договоров."
    linked_case_ids: list[str] = Field(default_factory=list)
    linked_position_ids: list[str] = Field(default_factory=list)
    linked_skill_ids: list[str] = Field(default_factory=list)


class CalcV2Req(BaseModel):
    case_id: str | None = None
    calc_type: str
    params: dict[str, Any] = Field(default_factory=dict)


class BufferReq(BaseModel):
    original_text: str
    profile_name: str = "standard"


class DocumentReq(BaseModel):
    doc_id: str | None = None
    doc_kind: str = "document"
    title: str
    provenance: str = "author:workspace"
    author: str = "Эксперт №1"
    body_text: str
    links: list[str] = Field(default_factory=list)
    collector_allowed: bool = True


class FindingReq(BaseModel):
    title: str
    provenance: str = "manual"
    author: str = "Эксперт №1"
    body_text: str
    links: list[str] = Field(default_factory=list)


def build_workplace_router(db_path: Path, event_bus: EventBus) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["stage02-workplace"])

    # W01: Answer versions & feedback
    @router.get("/cases/{case_id}/versions")
    def get_case_versions(case_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM case_answer_version WHERE case_id = ? ORDER BY version_no DESC",
                (case_id,),
            ).fetchall()
            return {"case_id": case_id, "versions": [dict(r) for r in rows]}
        finally:
            conn.close()

    @router.post("/cases/{case_id}/versions")
    def post_case_version(case_id: str, body: CaseVersionReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            try:
                res = save_case_version(conn, event_bus, case_id, body.answer_text, body.change_note)
            except ValueError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
            conn.commit()
            return res
        finally:
            conn.close()

    @router.get("/communication/feedback")
    def list_feedback() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM case_feedback ORDER BY created_at DESC LIMIT 50").fetchall()
            return {"items": [dict(r) for r in rows]}
        finally:
            conn.close()

    @router.post("/communication/feedback")
    def post_feedback(body: FeedbackReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = add_feedback(conn, event_bus, body.target_type, body.target_id, body.source, body.comment, body.case_id)
            conn.commit()
            return res
        finally:
            conn.close()

    # W02: Parser
    @router.get("/workplace/parser")
    def list_parses(case_id: str | None = Query(default=None)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            if case_id:
                rows = conn.execute("SELECT * FROM situation_parse WHERE case_id = ? ORDER BY created_at DESC", (case_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM situation_parse ORDER BY created_at DESC LIMIT 20").fetchall()
            items = []
            for r in rows:
                d = dict(r)
                d["levels"] = json.loads(d.pop("levels_json"))
                d["gaps"] = json.loads(d.pop("gaps_json"))
                d["alternatives"] = json.loads(d.pop("alternatives_json"))
                items.append(d)
            return {"items": items}
        finally:
            conn.close()

    @router.post("/workplace/parser")
    def run_parser(body: ParseReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = parse_situation(conn, event_bus, body.input_text, body.case_id)
            conn.commit()
            return res
        finally:
            conn.close()

    # W03 / W25 / W26: Legal base, query builder, edition diff
    @router.get("/legal/documents")
    def list_legal_docs(
        category: str | None = Query(default=None),
        q: str | None = Query(default=None),
    ) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            sql = "SELECT * FROM legal_document WHERE 1=1"
            params: list[Any] = []
            if category and category != "all":
                sql += " AND category = ?"
                params.append(category)
            if q:
                sql += " AND (LOWER(title) LIKE ? OR LOWER(ref_code) LIKE ? OR LOWER(body_text) LIKE ?)"
                pat = f"%{q.lower()}%"
                params.extend([pat, pat, pat])
            sql += " ORDER BY doc_id"
            rows = conn.execute(sql, tuple(params)).fetchall()
            return {"synthetic_corpus": True, "documents": [dict(r) for r in rows]}
        finally:
            conn.close()

    @router.get("/legal/diff/{doc_id}")
    def get_legal_diff(doc_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            try:
                return compare_legal_editions(conn, doc_id)
            except ValueError as exc:
                raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    # W04: Researcher
    @router.get("/legal/research")
    def list_research_tasks() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM research_task ORDER BY created_at DESC LIMIT 50").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["hypotheses"] = json.loads(d.pop("hypotheses_json"))
                d["evidence"] = json.loads(d.pop("evidence_json"))
                d["alternatives"] = json.loads(d.pop("alternatives_json"))
                out.append(d)
            return {"tasks": out}
        finally:
            conn.close()

    @router.post("/legal/research")
    def post_research_task(body: ResearchReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = create_research_task(
                conn, event_bus, body.problem, body.source_type, body.source_id,
                body.case_id, body.hypotheses, body.evidence, body.alternatives, body.conclusion,
            )
            conn.commit()
            return res
        finally:
            conn.close()

    # W05: Verifier
    @router.post("/legal/verify")
    def post_verify(body: VerifyReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = verify_references(conn, event_bus, body.references, body.case_id)
            conn.commit()
            return res
        finally:
            conn.close()

    # W06: News
    @router.get("/information/news")
    def list_news() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM news_article ORDER BY published_at DESC, created_at DESC").fetchall()
            return {"articles": [dict(r) for r in rows]}
        finally:
            conn.close()

    @router.post("/information/news")
    def post_news(body: NewsReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = ingest_news_article(
                conn, event_bus, body.title, body.source_name, body.branch,
                body.summary, body.importance, body.claim_to_check, body.linked_case_id,
            )
            conn.commit()
            return res
        finally:
            conn.close()

    # W07: Factcheck
    @router.get("/information/factcheck")
    def list_factchecks() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM factcheck_report ORDER BY created_at DESC LIMIT 30").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["claims"] = json.loads(d.pop("claims_json"))
                d["primary_sources"] = json.loads(d.pop("primary_sources_json"))
                d["evidence"] = json.loads(d.pop("evidence_json"))
                d["counter_evidence"] = json.loads(d.pop("counter_evidence_json"))
                d["hypotheses"] = json.loads(d.pop("hypotheses_json"))
                out.append(d)
            return {"reports": out}
        finally:
            conn.close()

    @router.post("/information/factcheck")
    def post_factcheck(body: FactcheckReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = run_factcheck(conn, event_bus, body.material_title, body.claims, body.article_id, body.primary_sources)
            conn.commit()
            return res
        finally:
            conn.close()

    # W08: Law changes
    @router.get("/monitor/changes")
    def list_law_changes() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM law_change ORDER BY created_at DESC LIMIT 30").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["linked_case_ids"] = json.loads(d.pop("linked_case_ids_json"))
                d["linked_position_ids"] = json.loads(d.pop("linked_position_ids_json"))
                d["linked_skill_ids"] = json.loads(d.pop("linked_skill_ids_json"))
                out.append(d)
            return {"changes": out}
        finally:
            conn.close()

    @router.post("/monitor/changes")
    def post_law_change(body: LawChangeReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = register_law_change(
                conn, event_bus, body.title, body.effective_date, body.transitional_note,
                body.linked_case_ids, body.linked_position_ids, body.linked_skill_ids, body.doc_id,
            )
            conn.commit()
            return res
        finally:
            conn.close()

    # W09: Calculators v2
    @router.post("/tools/calculate")
    def post_calc_v2(body: CalcV2Req) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            try:
                res = run_calculator(conn, event_bus, body.calc_type, body.params, body.case_id)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            conn.commit()
            return res
        finally:
            conn.close()

    @router.get("/tools/calculate/history")
    def list_calc_history() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM calc_run ORDER BY created_at DESC LIMIT 25").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["input"] = json.loads(d.pop("input_json"))
                d["result"] = json.loads(d.pop("result_json"))
                out.append(d)
            return {"runs": out}
        finally:
            conn.close()

    # W10: Graphs (5 types)
    @router.get("/graphs")
    def get_graphs(
        graph_type: str = Query(default="all"),
        q: str | None = Query(default=None),
    ) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            if graph_type != "all":
                nodes = [dict(r) for r in conn.execute("SELECT * FROM graph_node WHERE graph_type = ?", (graph_type,)).fetchall()]
                edges = [dict(r) for r in conn.execute("SELECT * FROM graph_edge WHERE graph_type = ?", (graph_type,)).fetchall()]
            else:
                nodes = [dict(r) for r in conn.execute("SELECT * FROM graph_node ORDER BY graph_type, node_id").fetchall()]
                edges = [dict(r) for r in conn.execute("SELECT * FROM graph_edge ORDER BY graph_type, edge_id").fetchall()]
            if q:
                ql = q.lower()
                nodes = [n for n in nodes if ql in n["label"].lower() or ql in (n.get("source_ref") or "").lower()]
                nids = {n["node_id"] for n in nodes}
                edges = [e for e in edges if e["from_node"] in nids or e["to_node"] in nids]
            return {
                "graph_type": graph_type,
                "available_types": ["historical", "normative", "relations", "positions", "contradictions"],
                "nodes": nodes,
                "edges": edges,
            }
        finally:
            conn.close()

    # W11: Text buffer
    @router.post("/tools/buffer")
    def post_buffer(body: BufferReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = run_buffer_cleanup(conn, event_bus, body.original_text, body.profile_name)
            conn.commit()
            return res
        finally:
            conn.close()

    # W12 / W13 / W14: Documents & library
    @router.get("/authoring/documents")
    def list_documents(doc_kind: str | None = Query(default=None)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            if doc_kind:
                rows = conn.execute("SELECT * FROM workspace_document WHERE doc_kind = ? ORDER BY updated_at DESC", (doc_kind,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM workspace_document ORDER BY updated_at DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["links"] = json.loads(d.pop("links_json"))
                d["collector_allowed"] = bool(d["collector_allowed"])
                out.append(d)
            return {"documents": out}
        finally:
            conn.close()

    @router.post("/authoring/documents")
    def post_document(body: DocumentReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = save_workspace_document(
                conn, event_bus, body.title, body.body_text, body.doc_kind,
                body.provenance, body.author, body.doc_id, body.links, body.collector_allowed,
            )
            conn.commit()
            return res
        finally:
            conn.close()

    # W15: Findings
    @router.get("/authoring/findings")
    def list_findings() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute("SELECT * FROM workspace_finding ORDER BY created_at DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["links"] = json.loads(d.pop("links_json"))
                out.append(d)
            return {"findings": out}
        finally:
            conn.close()

    @router.post("/authoring/findings")
    def post_finding(body: FindingReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = create_finding(conn, event_bus, body.title, body.body_text, body.provenance, body.author, body.links)
            conn.commit()
            return res
        finally:
            conn.close()

    # W24: Reference directories
    @router.get("/tools/directories")
    def list_directories(directory_type: str | None = Query(default=None)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            if directory_type:
                rows = conn.execute("SELECT * FROM reference_directory WHERE directory_type = ? ORDER BY entry_id", (directory_type,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM reference_directory ORDER BY directory_type, entry_id").fetchall()
            return {"entries": [dict(r) for r in rows]}
        finally:
            conn.close()

    return router
