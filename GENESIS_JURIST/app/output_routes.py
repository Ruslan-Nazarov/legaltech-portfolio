"""FastAPI APIRouter for Stage 06: Output Gateway & External Platform (G03, X01-X04)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field

from .db import connect
from .event_bus import EventBus
from .output_service import (
    PRODUCT_KINDS,
    approve_package,
    compile_package,
    compute_packages_diff,
    create_draft_package,
    execute_external_package_query,
    parse_package_row,
    publish_package,
    scan_privacy_and_sanitize,
    submit_external_feedback,
)

DEMO_API_KEY = "demo-gigalegal-key"


class CreatePackageDraftReq(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    product_kind: str = "expert_package"
    title: str = Field(min_length=2)
    author_label: str = "Эксперт №1 (Синтетический профиль)"
    version: str = "v1.2"
    domain_scope: str = "ЖКХ и гражданско-правовая практика РФ"
    selected_position_ids: list[str] = Field(default_factory=list)
    selected_principle_ids: list[str] = Field(default_factory=list)
    selected_method_ids: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    changelog: str = ""
    parent_package_id: str | None = None


class ApprovePackageReq(BaseModel):
    author_id: str = "expert-civil-zhkh"


class PublishPackageReq(BaseModel):
    published_by: str = "expert-civil-zhkh"


class ExternalPackageQueryReq(BaseModel):
    package_id: str
    query: str
    client_name: str = "External-Platform-Demo"
    transport: str = "EXTERNAL_UI"


class ExternalFeedbackReq(BaseModel):
    request_id: str | None = None
    package_id: str | None = None
    package_version: str | None = None
    client_label: str = "External-User"
    kind: str = Field(default="quality_note", pattern="^(quality_note|missing_condition|error_report|clarification_request)$")
    text: str = Field(min_length=3)


class PrivacyScanReq(BaseModel):
    text: str


def build_output_router(db_path: Path, event_bus: EventBus) -> APIRouter:
    router = APIRouter(prefix="/api/v1/output", tags=["output-gateway-v6"])

    @router.get("/overview")
    def output_overview(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            total = conn.execute(
                "SELECT COUNT(*) FROM expert_package WHERE profile_id = ?", (profile_id,)
            ).fetchone()[0]
            published = conn.execute(
                "SELECT COUNT(*) FROM expert_package WHERE profile_id = ? AND status = 'published'", (profile_id,)
            ).fetchone()[0]
            drafts = conn.execute(
                "SELECT COUNT(*) FROM expert_package WHERE profile_id = ? AND status = 'draft'", (profile_id,)
            ).fetchone()[0]
            ext_reqs = conn.execute("SELECT COUNT(*) FROM external_request_log").fetchone()[0]
            blocked_reqs = conn.execute(
                "SELECT COUNT(*) FROM external_request_log WHERE http_status >= 400"
            ).fetchone()[0]
            feedback_cnt = conn.execute("SELECT COUNT(*) FROM external_feedback_submission").fetchone()[0]
            return {
                "profile_id": profile_id,
                "product_kinds": list(PRODUCT_KINDS),
                "total_packages": total,
                "published_packages": published,
                "draft_packages": drafts,
                "external_requests": ext_reqs,
                "blocked_requests": blocked_reqs,
                "feedback_submissions": feedback_cnt,
                "isolation_rules": {
                    "drafts_exposed_externally": False,
                    "client_facts_exposed": False,
                    "archive_access_via_mcp": False,
                    "interview_access_via_mcp": False,
                    "direct_collector_publish": False,
                },
            }
        finally:
            conn.close()

    @router.get("/elements")
    def list_selectable_elements(profile_id: str = Query(default="expert-civil-zhkh")) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                """
                SELECT object_id, object_kind, title, summary, confirmation_status,
                       actuality_status, current_version, origin_kind, source_ref
                FROM profile_object
                WHERE profile_id = ?
                ORDER BY object_kind, object_id
                """,
                (profile_id,),
            ).fetchall()
            return {"elements": [dict(r) for r in rows]}
        finally:
            conn.close()

    @router.get("/packages")
    def list_packages(
        profile_id: str = Query(default="expert-civil-zhkh"),
        published_only: bool = Query(default=False),
    ) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            if published_only:
                rows = conn.execute(
                    "SELECT * FROM expert_package WHERE profile_id = ? AND status = 'published' ORDER BY created_at DESC",
                    (profile_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM expert_package WHERE profile_id = ? ORDER BY created_at DESC",
                    (profile_id,),
                ).fetchall()
            return {"packages": [parse_package_row(r) for r in rows]}
        finally:
            conn.close()

    @router.get("/packages/diff")
    def packages_diff(
        from_id: str = Query(...),
        to_id: str = Query(...),
    ) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            return compute_packages_diff(conn, from_id, to_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.get("/packages/{package_id}")
    def get_package_detail(package_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            row = conn.execute(
                "SELECT * FROM expert_package WHERE package_id = ?", (package_id,)
            ).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Package not found")
            return {"package": parse_package_row(row)}
        finally:
            conn.close()

    @router.post("/packages")
    def create_package(body: CreatePackageDraftReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = create_draft_package(
                conn,
                profile_id=body.profile_id,
                product_kind=body.product_kind,
                title=body.title,
                author_label=body.author_label,
                version=body.version,
                domain_scope=body.domain_scope,
                selected_position_ids=body.selected_position_ids,
                selected_principle_ids=body.selected_principle_ids,
                selected_method_ids=body.selected_method_ids,
                conditions=body.conditions,
                limitations=body.limitations,
                changelog=body.changelog,
                parent_package_id=body.parent_package_id,
            )
            conn.commit()
            return res
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.post("/packages/{package_id}/compile")
    def compile_package_endpoint(package_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = compile_package(conn, event_bus, package_id)
            conn.commit()
            return res
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            conn.commit()
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.post("/packages/{package_id}/approve")
    def approve_package_endpoint(package_id: str, body: ApprovePackageReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = approve_package(conn, package_id, body.author_id)
            conn.commit()
            return res
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.post("/packages/{package_id}/publish")
    def publish_package_endpoint(package_id: str, body: PublishPackageReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = publish_package(conn, event_bus, package_id, body.published_by)
            conn.commit()
            return res
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.post("/privacy-scan")
    def privacy_scan_endpoint(body: PrivacyScanReq) -> dict[str, Any]:
        return scan_privacy_and_sanitize(body.text)

    # --- External Platform Endpoints (strict published-only boundary) ---
    @router.get("/external/packages")
    def external_list_published_packages(
        x_api_key: str | None = Header(default=None),
    ) -> dict[str, Any]:
        if x_api_key is not None and x_api_key.strip() != DEMO_API_KEY:
            raise HTTPException(status_code=401, detail="Invalid X-API-Key header")
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM expert_package WHERE status = 'published' ORDER BY published_at DESC"
            ).fetchall()
            return {
                "mode": "published_only_read_only",
                "drafts_included": False,
                "packages": [parse_package_row(r) for r in rows],
            }
        finally:
            conn.close()

    @router.post("/external/query")
    def external_query_package(body: ExternalPackageQueryReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            res = execute_external_package_query(
                conn,
                event_bus,
                package_id=body.package_id,
                query=body.query,
                client_name=body.client_name,
                transport=body.transport,
            )
            conn.commit()
            return res
        except KeyError as exc:
            conn.commit()
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            conn.commit()
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.get("/external/logs")
    def external_request_logs(limit: int = Query(default=40, ge=1, le=200)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM external_request_log ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["used_elements"] = json.loads(d.pop("used_elements_json", "[]"))
                d["is_synthetic_comparison"] = bool(d.get("is_synthetic_comparison"))
                out.append(d)
            return {"logs": out}
        finally:
            conn.close()

    @router.post("/external/feedback")
    def external_feedback_create(body: ExternalFeedbackReq) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            fb = submit_external_feedback(
                conn,
                request_id=body.request_id,
                package_id=body.package_id,
                package_version=body.package_version,
                client_label=body.client_label,
                kind=body.kind,
                text=body.text,
            )
            conn.commit()
            return {"feedback": fb}
        finally:
            conn.close()

    @router.get("/external/feedback")
    def external_feedback_list(limit: int = Query(default=30, ge=1, le=100)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM external_feedback_submission ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return {"feedback": [dict(r) for r in rows]}
        finally:
            conn.close()

    return router
