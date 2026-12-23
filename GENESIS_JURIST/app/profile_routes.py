"""FastAPI APIRouter for Stage 05: Professional Profile, History & 5 Graphs (C16-C20)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .db import connect, utc_now
from .event_bus import EventBus
from .profile_service import (
    ACTUALITY_STATUSES,
    CONFIRMATION_STATUSES,
    GRAPH_KINDS,
    GRAPH_LABELS,
    OBJECT_KINDS,
    ORIGIN_KINDS,
    compare_ai_author_texts,
    confirm_profile_object,
    create_profile_object,
    parse_json_fields,
    reject_profile_object,
    release_profile_snapshot,
)


class CreateProfileObjectReq(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    canonical_key: str = Field(min_length=3)
    object_kind: str = "knowledge"
    domain_area: str = "zhkh_civil"
    title: str = Field(min_length=2)
    summary: str = Field(min_length=2)
    origin_kind: str = "hypothesis"
    source_ref: str | None = None
    source_created_at: str | None = None
    emerged_at: str | None = None
    law_effective_at: str | None = None
    author_disclosed: bool = False
    payload: dict[str, Any] = Field(default_factory=dict)
    ai_comparison: dict[str, Any] = Field(default_factory=dict)
    alt_causes: list[dict[str, Any]] = Field(default_factory=list)


class ConfirmProfileObjectReq(BaseModel):
    author_id: str = "expert-civil-zhkh"
    new_title: str | None = None
    new_summary: str | None = None
    change_reason: str = "Подтверждено автором"
    cause_kind: str = "practice_change"
    alt_causes: list[dict[str, Any]] | None = None
    law_effective_at: str | None = None


class RejectProfileObjectReq(BaseModel):
    author_id: str = "expert-civil-zhkh"
    reason: str = "Отклонено автором"


class ReleaseSnapshotReq(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    title: str = "Обновление единого профессионального слепка"
    changelog: str = "Релиз подтверждённых объектов профиля."
    released_by: str = "expert-civil-zhkh"


class UpdateInitTaskReq(BaseModel):
    status: str = Field(pattern="^(pending|running|waiting_author|completed)$")
    notes: str | None = None


class AiCompareReq(BaseModel):
    before_ai: str
    author_edit: str


def build_profile_router(db_path: Path, event_bus: EventBus) -> APIRouter:
    router = APIRouter(prefix="/api/v1/profile", tags=["profile-v5"])

    @router.get("/overview")
    def profile_overview(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            total_obj = conn.execute(
                "SELECT COUNT(*) FROM profile_object WHERE profile_id = ?", (profile_id,)
            ).fetchone()[0]
            confirmed_obj = conn.execute(
                "SELECT COUNT(*) FROM profile_object WHERE profile_id = ? AND confirmation_status = 'confirmed'",
                (profile_id,),
            ).fetchone()[0]
            unconfirmed_obj = conn.execute(
                "SELECT COUNT(*) FROM profile_object WHERE profile_id = ? AND confirmation_status = 'unconfirmed'",
                (profile_id,),
            ).fetchone()[0]
            versions_cnt = conn.execute(
                "SELECT COUNT(*) FROM profile_object_version v JOIN profile_object o ON v.object_id = o.object_id WHERE o.profile_id = ?",
                (profile_id,),
            ).fetchone()[0]
            snaps_cnt = conn.execute(
                "SELECT COUNT(*) FROM profile_snapshot WHERE profile_id = ?", (profile_id,)
            ).fetchone()[0]
            tasks_done = conn.execute(
                "SELECT COUNT(*) FROM profile_init_task WHERE profile_id = ? AND status = 'completed'",
                (profile_id,),
            ).fetchone()[0]
            tasks_total = conn.execute(
                "SELECT COUNT(*) FROM profile_init_task WHERE profile_id = ?", (profile_id,)
            ).fetchone()[0]
            nodes_cnt = conn.execute(
                "SELECT COUNT(*) FROM profile_graph_node WHERE profile_id = ?", (profile_id,)
            ).fetchone()[0]
            edges_cnt = conn.execute(
                "SELECT COUNT(*) FROM profile_graph_edge WHERE profile_id = ?", (profile_id,)
            ).fetchone()[0]
            return {
                "profile_id": profile_id,
                "single_continuous_model": True,
                "absolute_completeness_pct": None,
                "completeness_note": "Охват источников отображается по категориям; абсолютный процент полноты не выдумывается.",
                "counts": {
                    "objects": total_obj,
                    "confirmed": confirmed_obj,
                    "unconfirmed": unconfirmed_obj,
                    "versions": versions_cnt,
                    "snapshots": snaps_cnt,
                    "init_tasks_done": tasks_done,
                    "init_tasks_total": tasks_total,
                    "graph_nodes": nodes_cnt,
                    "graph_edges": edges_cnt,
                },
                "enums": {
                    "object_kinds": list(OBJECT_KINDS),
                    "origin_kinds": list(ORIGIN_KINDS),
                    "confirmation_statuses": list(CONFIRMATION_STATUSES),
                    "actuality_statuses": list(ACTUALITY_STATUSES),
                    "graph_kinds": list(GRAPH_KINDS),
                },
            }
        finally:
            conn.close()

    @router.get("/init-tasks")
    def list_init_tasks(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM profile_init_task WHERE profile_id = ? ORDER BY phase_order ASC",
                (profile_id,),
            ).fetchall()
            return {"count": len(rows), "tasks": [dict(r) for r in rows]}
        finally:
            conn.close()

    @router.patch("/init-tasks/{task_id}")
    def update_init_task(task_id: str, body: UpdateInitTaskReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            row = conn.execute("SELECT * FROM profile_init_task WHERE task_id = ?", (task_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Init task not found")
            notes = body.notes if body.notes is not None else row["notes"]
            conn.execute(
                "UPDATE profile_init_task SET status = ?, notes = ?, updated_at = ? WHERE task_id = ?",
                (body.status, notes, utc_now(), task_id),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM profile_init_task WHERE task_id = ?", (task_id,)).fetchone())
        finally:
            conn.close()

    @router.get("/source-coverage")
    def get_source_coverage(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM profile_source_coverage WHERE profile_id = ? ORDER BY source_type ASC",
                (profile_id,),
            ).fetchall()
            return {
                "profile_id": profile_id,
                "absolute_completeness_pct": None,
                "note": "Показан фактический охват подключённых источников без ложного абсолютного процента полноты.",
                "coverage": [dict(r) for r in rows],
            }
        finally:
            conn.close()

    @router.get("/objects")
    def list_objects(
        profile_id: str = Query(default="expert-civil-zhkh"),
        kind: str | None = Query(default=None),
        origin_kind: str | None = Query(default=None),
        confirmation_status: str | None = Query(default=None),
        actuality_status: str | None = Query(default=None),
    ) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            clauses = ["profile_id = ?"]
            params: list[Any] = [profile_id]
            if kind:
                clauses.append("object_kind = ?")
                params.append(kind)
            if origin_kind:
                clauses.append("origin_kind = ?")
                params.append(origin_kind)
            if confirmation_status:
                clauses.append("confirmation_status = ?")
                params.append(confirmation_status)
            if actuality_status:
                clauses.append("actuality_status = ?")
                params.append(actuality_status)
            sql = f"SELECT * FROM profile_object WHERE {' AND '.join(clauses)} ORDER BY object_kind ASC, updated_at DESC"
            rows = conn.execute(sql, tuple(params)).fetchall()
            return {"count": len(rows), "objects": [parse_json_fields(dict(r)) for r in rows]}
        finally:
            conn.close()

    @router.get("/objects/{object_id}")
    def get_object_detail(object_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            row = conn.execute("SELECT * FROM profile_object WHERE object_id = ?", (object_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Profile object not found")
            versions = conn.execute(
                "SELECT * FROM profile_object_version WHERE object_id = ? ORDER BY version_no DESC",
                (object_id,),
            ).fetchall()
            return {
                "object": parse_json_fields(dict(row)),
                "versions": [parse_json_fields(dict(v)) for v in versions],
            }
        finally:
            conn.close()

    @router.post("/objects")
    def post_object(body: CreateProfileObjectReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = create_profile_object(
                conn, event_bus,
                profile_id=body.profile_id,
                canonical_key=body.canonical_key,
                object_kind=body.object_kind,
                domain_area=body.domain_area,
                title=body.title,
                summary=body.summary,
                origin_kind=body.origin_kind,
                source_ref=body.source_ref,
                source_created_at=body.source_created_at,
                emerged_at=body.emerged_at,
                law_effective_at=body.law_effective_at,
                author_disclosed=body.author_disclosed,
                payload=body.payload,
                ai_comparison=body.ai_comparison,
                alt_causes=body.alt_causes,
            )
            conn.commit()
            return res
        finally:
            conn.close()

    @router.post("/objects/{object_id}/confirm")
    def post_confirm_object(object_id: str, body: ConfirmProfileObjectReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = confirm_profile_object(
                conn, event_bus,
                object_id=object_id,
                author_id=body.author_id,
                new_title=body.new_title,
                new_summary=body.new_summary,
                change_reason=body.change_reason,
                cause_kind=body.cause_kind,
                alt_causes=body.alt_causes,
                law_effective_at=body.law_effective_at,
            )
            conn.commit()
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.post("/objects/{object_id}/reject")
    def post_reject_object(object_id: str, body: RejectProfileObjectReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = reject_profile_object(
                conn, event_bus,
                object_id=object_id,
                author_id=body.author_id,
                reason=body.reason,
            )
            conn.commit()
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.get("/snapshots")
    def list_snapshots(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM profile_snapshot WHERE profile_id = ? ORDER BY created_at DESC, snapshot_id DESC",
                (profile_id,),
            ).fetchall()
            return {"count": len(rows), "snapshots": [parse_json_fields(dict(r)) for r in rows]}
        finally:
            conn.close()

    @router.post("/snapshots/release")
    def post_release_snapshot(body: ReleaseSnapshotReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = release_profile_snapshot(
                conn, event_bus,
                profile_id=body.profile_id,
                title=body.title,
                changelog=body.changelog,
                released_by=body.released_by,
            )
            conn.commit()
            return res
        finally:
            conn.close()

    @router.get("/graphs")
    def list_graphs(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            items = []
            for gk in GRAPH_KINDS:
                nc = conn.execute(
                    "SELECT COUNT(*) FROM profile_graph_node WHERE profile_id = ? AND graph_kind = ?",
                    (profile_id, gk),
                ).fetchone()[0]
                ec = conn.execute(
                    "SELECT COUNT(*) FROM profile_graph_edge WHERE profile_id = ? AND graph_kind = ?",
                    (profile_id, gk),
                ).fetchone()[0]
                items.append({"graph_kind": gk, "label": GRAPH_LABELS[gk], "nodes": nc, "edges": ec})
            return {"separate_from_w10_legal_graphs": True, "graphs": items}
        finally:
            conn.close()

    @router.get("/graphs/{graph_kind}")
    def get_graph(graph_kind: str, profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        if graph_kind not in GRAPH_KINDS:
            raise HTTPException(status_code=404, detail=f"Unknown graph_kind: {graph_kind}")
        conn = connect(db_path)
        try:
            nodes = conn.execute(
                "SELECT * FROM profile_graph_node WHERE profile_id = ? AND graph_kind = ? ORDER BY node_id",
                (profile_id, graph_kind),
            ).fetchall()
            edges = conn.execute(
                "SELECT * FROM profile_graph_edge WHERE profile_id = ? AND graph_kind = ? ORDER BY edge_id",
                (profile_id, graph_kind),
            ).fetchall()
            return {
                "graph_kind": graph_kind,
                "label": GRAPH_LABELS[graph_kind],
                "separate_from_w10_legal_graphs": True,
                "nodes": [parse_json_fields(dict(n)) for n in nodes],
                "edges": [dict(e) for e in edges],
            }
        finally:
            conn.close()

    @router.get("/graphs/{graph_kind}/node/{node_id}/provenance")
    def get_node_provenance(graph_kind: str, node_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            node = conn.execute(
                "SELECT * FROM profile_graph_node WHERE graph_kind = ? AND node_id = ?",
                (graph_kind, node_id),
            ).fetchone()
            if not node:
                raise HTTPException(status_code=404, detail="Graph node not found")
            edges = conn.execute(
                "SELECT * FROM profile_graph_edge WHERE source_node_id = ? OR target_node_id = ?",
                (node_id, node_id),
            ).fetchall()
            ref_obj = None
            versions = []
            if node["ref_object_id"]:
                obj_row = conn.execute(
                    "SELECT * FROM profile_object WHERE object_id = ?", (node["ref_object_id"],)
                ).fetchone()
                if obj_row:
                    ref_obj = parse_json_fields(dict(obj_row))
                    ver_rows = conn.execute(
                        "SELECT * FROM profile_object_version WHERE object_id = ? ORDER BY version_no DESC",
                        (node["ref_object_id"],),
                    ).fetchall()
                    versions = [parse_json_fields(dict(v)) for v in ver_rows]
            return {
                "node": parse_json_fields(dict(node)),
                "edges": [dict(e) for e in edges],
                "referenced_object": ref_obj,
                "versions": versions,
            }
        finally:
            conn.close()

    @router.post("/ai-compare")
    def post_ai_compare(body: AiCompareReq) -> dict[str, Any]:
        return compare_ai_author_texts(body.before_ai, body.author_edit)

    return router
