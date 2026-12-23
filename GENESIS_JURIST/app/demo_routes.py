"""FastAPI router for Stage 07: Demo Engine (/api/v1/demo-engine/*)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .db import connect
from .demo_seed import DEMO_SEED_KEY
from .demo_service import (
    build_enriched_architecture_map,
    execute_step,
    get_scenario_detail,
    list_runs,
    list_scenarios,
    reset_synthetic_demo,
    start_run,
    update_run_state,
)
from .event_bus import EventBus


class DemoRunStartRequest(BaseModel):
    scenario_id: str = "OVERVIEW"
    mode: str = Field(default="manual", pattern="^(manual|auto)$")
    seed_key: str = DEMO_SEED_KEY


class DemoStepExecRequest(BaseModel):
    step_id: str
    target_found: bool = True
    error_detail: str | None = None


class DemoRunStateRequest(BaseModel):
    status: str = Field(pattern="^(running|paused|completed|exited|error)$")
    current_step_order: int | None = None


class DemoResetRequest(BaseModel):
    seed_key: str = DEMO_SEED_KEY


def build_demo_router(db_path: Path, event_bus: EventBus) -> APIRouter:
    router = APIRouter(prefix="/api/v1/demo-engine", tags=["demo-engine"])

    @router.get("/scenarios")
    def api_list_scenarios() -> dict[str, Any]:
        conn = connect(db_path)
        try:
            items = list_scenarios(conn)
            return {
                "seed_key": DEMO_SEED_KEY,
                "total": len(items),
                "scenarios": items,
            }
        finally:
            conn.close()

    @router.get("/scenarios/{scenario_id}")
    def api_get_scenario(scenario_id: str) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            data = get_scenario_detail(conn, scenario_id.upper())
            if not data:
                raise HTTPException(status_code=404, detail=f"Scenario not found: {scenario_id}")
            return data
        finally:
            conn.close()

    @router.post("/runs/start")
    def api_start_run(body: DemoRunStartRequest) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            return start_run(conn, body.scenario_id.upper(), mode=body.mode, seed_key=body.seed_key)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.post("/runs/{run_id}/step")
    def api_exec_step(run_id: str, body: DemoStepExecRequest) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            return execute_step(
                conn,
                event_bus,
                run_id=run_id,
                step_id=body.step_id,
                target_found=body.target_found,
                error_detail=body.error_detail,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.post("/runs/{run_id}/state")
    def api_update_run_state(run_id: str, body: DemoRunStateRequest) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            return update_run_state(
                conn,
                run_id=run_id,
                status=body.status,
                current_step_order=body.current_step_order,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        finally:
            conn.close()

    @router.get("/runs")
    def api_list_runs(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
        conn = connect(db_path)
        try:
            items = list_runs(conn, limit=limit)
            return {"total": len(items), "runs": items}
        finally:
            conn.close()

    @router.post("/reset")
    def api_reset_demo(body: DemoResetRequest) -> dict[str, Any]:
        return reset_synthetic_demo(db_path, event_bus, seed_key=body.seed_key)

    @router.get("/architecture-map")
    def api_enriched_arch_map() -> dict[str, Any]:
        return build_enriched_architecture_map()

    return router
