"""Service layer for Stage 07: Demo Engine."""

from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from .contracts import EventEnvelope
from .db import connect, init_db, utc_now
from .demo_seed import DEMO_SEED_KEY
from .domain import calculate_financials
from .event_bus import EventBus
from .registry import MODULE_REGISTRY, build_architecture_map


def _serialize_scenario(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "scenario_id": row["scenario_id"],
        "code": row["code"],
        "title": row["title"],
        "description": row["description"],
        "category": row["category"],
        "duration_sec": row["duration_sec"],
        "seed_key": row["seed_key"],
        "is_mock": bool(row["is_mock"]),
        "step_count": row["step_count"],
        "linked_ids": json.loads(row["linked_ids_json"] or "[]"),
        "status": row["status"],
        "updated_at": row["updated_at"],
    }


def _serialize_step(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "step_id": row["step_id"],
        "scenario_id": row["scenario_id"],
        "step_order": row["step_order"],
        "route": row["route"],
        "screen": row["screen"],
        "tab": row["tab"],
        "target_id": row["target_id"],
        "title": row["title"],
        "explanation": row["explanation"],
        "action_kind": row["action_kind"],
        "action_payload": json.loads(row["action_payload_json"] or "{}"),
        "expected_event": row["expected_event"],
        "expected_state": row["expected_state"],
        "duration_ms": row["duration_ms"],
        "transition_condition": row["transition_condition"],
        "is_mock": bool(row["is_mock"]),
        "linked_ids": json.loads(row["linked_ids_json"] or "[]"),
    }


def _serialize_run(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "run_id": row["run_id"],
        "scenario_id": row["scenario_id"],
        "seed_key": row["seed_key"],
        "mode": row["mode"],
        "status": row["status"],
        "current_step_order": row["current_step_order"],
        "total_steps": row["total_steps"],
        "started_at": row["started_at"],
        "updated_at": row["updated_at"],
        "finished_at": row["finished_at"],
        "error_message": row["error_message"],
    }


def list_scenarios(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT * FROM demo_scenario
        ORDER BY CASE WHEN category = 'overview' THEN 0 ELSE 1 END, scenario_id ASC
        """
    ).fetchall()
    return [_serialize_scenario(r) for r in rows]


def get_scenario_detail(conn: sqlite3.Connection, scenario_id: str) -> dict[str, Any] | None:
    sc_row = conn.execute(
        "SELECT * FROM demo_scenario WHERE scenario_id = ?", (scenario_id,)
    ).fetchone()
    if not sc_row:
        return None
    step_rows = conn.execute(
        "SELECT * FROM demo_step WHERE scenario_id = ? ORDER BY step_order ASC",
        (scenario_id,),
    ).fetchall()
    data = _serialize_scenario(sc_row)
    data["steps"] = [_serialize_step(r) for r in step_rows]
    return data


def start_run(
    conn: sqlite3.Connection,
    scenario_id: str,
    mode: str = "manual",
    seed_key: str = DEMO_SEED_KEY,
) -> dict[str, Any]:
    sc = get_scenario_detail(conn, scenario_id)
    if not sc:
        raise ValueError(f"Scenario not found: {scenario_id}")
    now = utc_now()
    run_id = f"DRUN-{uuid.uuid4().hex[:8].upper()}"
    conn.execute(
        """
        INSERT INTO demo_run (
            run_id, scenario_id, seed_key, mode, status,
            current_step_order, total_steps, started_at, updated_at
        ) VALUES (?, ?, ?, ?, 'running', 1, ?, ?, ?)
        """,
        (run_id, scenario_id, seed_key or sc["seed_key"], mode, sc["step_count"], now, now),
    )
    conn.commit()
    run_row = conn.execute("SELECT * FROM demo_run WHERE run_id = ?", (run_id,)).fetchone()
    return {
        "run": _serialize_run(run_row),
        "scenario": sc,
    }


def _run_step_action(conn: sqlite3.Connection, step: dict[str, Any]) -> dict[str, Any]:
    kind = step["action_kind"]
    payload = step["action_payload"]
    if kind == "run_calc":
        return {
            "action": "run_calc",
            "result": calculate_financials(
                principal_str=str(payload.get("principal", "1500000.00")),
                days=int(payload.get("days", 45)),
                annual_rate_pct_str=str(payload.get("annual_rate_pct", "21.00")),
                penalty_daily_pct_str=str(payload.get("penalty_daily_pct", "0.10")),
            ),
        }
    if kind == "verify_state":
        check = payload.get("check", "")
        if check == "case_exists":
            row = conn.execute("SELECT case_id, title, status FROM workplace_case WHERE case_id = ?", (payload.get("case_id", "DEMO-101"),)).fetchone()
            return {"check": check, "ok": bool(row), "data": dict(row) if row else None}
        if check == "shift_exists":
            row = conn.execute("SELECT shift_id, title, status, valid_time, recorded_time FROM shift_object WHERE shift_id = ?", (payload.get("shift_id", "SHIFT-101"),)).fetchone()
            return {"check": check, "ok": bool(row), "data": dict(row) if row else None}
        if check == "position_exists":
            row = conn.execute("SELECT position_id, title, status FROM position WHERE position_id = ?", (payload.get("position_id", "POS-001"),)).fetchone()
            return {"check": check, "ok": bool(row), "data": dict(row) if row else None}
        if check == "profile_snapshot_count":
            cnt = conn.execute("SELECT COUNT(*) AS c FROM profile_snapshot").fetchone()["c"]
            return {"check": check, "ok": cnt >= 1, "count": cnt}
        if check == "profile_versions_count":
            cnt = conn.execute("SELECT COUNT(*) AS c FROM profile_object_version").fetchone()["c"]
            return {"check": check, "ok": cnt >= 1, "count": cnt}
        if check == "collector_sources_count":
            cnt = conn.execute("SELECT COUNT(*) AS c FROM collector_source").fetchone()["c"]
            return {"check": check, "ok": cnt >= 1, "count": cnt}
        if check == "collector_research_count":
            cnt = conn.execute("SELECT COUNT(*) AS c FROM collector_research").fetchone()["c"]
            return {"check": check, "ok": cnt >= 1, "count": cnt}
        if check == "skill_release_count":
            cnt = conn.execute("SELECT COUNT(*) AS c FROM skill_release").fetchone()["c"]
            return {"check": check, "ok": cnt >= 1, "count": cnt}
        if check == "published_packages":
            rows = conn.execute("SELECT package_id, version, status FROM expert_package WHERE status = 'published' ORDER BY package_id").fetchall()
            return {"check": check, "ok": len(rows) >= 1, "packages": [dict(r) for r in rows]}
        if check == "external_logs_count":
            cnt = conn.execute("SELECT COUNT(*) AS c FROM external_request_log").fetchone()["c"]
            return {"check": check, "ok": True, "count": cnt}
    return {"action": kind, "payload": payload, "ok": True}


def execute_step(
    conn: sqlite3.Connection,
    event_bus: EventBus,
    run_id: str,
    step_id: str,
    target_found: bool = True,
    error_detail: str | None = None,
) -> dict[str, Any]:
    run_row = conn.execute("SELECT * FROM demo_run WHERE run_id = ?", (run_id,)).fetchone()
    if not run_row:
        raise ValueError(f"Demo run not found: {run_id}")
    step_row = conn.execute("SELECT * FROM demo_step WHERE step_id = ?", (step_id,)).fetchone()
    if not step_row:
        raise ValueError(f"Demo step not found: {step_id}")

    step = _serialize_step(step_row)
    now = utc_now()

    if not target_found:
        msg = error_detail or f"Target selector not found in DOM: {step['target_id']}"
        ev = EventEnvelope(
            type="demo.target_missing",
            occurred_at=now,
            recorded_at=now,
            producer="T01",
            actor_id="demo-guide",
            object_type="demo_step",
            object_id=step["step_id"],
            correlation_id=run_id,
            payload={
                "run_id": run_id,
                "scenario_id": step["scenario_id"],
                "step_id": step["step_id"],
                "target_id": step["target_id"],
                "error": msg,
            },
            demo_flag=True,
        )
        receipt = event_bus.publish(conn, ev)
        conn.execute(
            """
            INSERT INTO demo_run_step_log (
                run_id, scenario_id, step_id, step_order, target_id, target_found,
                event_id, emitted_event_type, action_result_json, status, error_detail, executed_at
            ) VALUES (?, ?, ?, ?, ?, 0, ?, 'demo.target_missing', '{}', 'missing_target', ?, ?)
            """,
            (run_id, step["scenario_id"], step["step_id"], step["step_order"], step["target_id"], receipt.event_id, msg, now),
        )
        conn.execute(
            """
            UPDATE demo_run
            SET status = 'error', current_step_order = ?, error_message = ?, updated_at = ?
            WHERE run_id = ?
            """,
            (step["step_order"], msg, now, run_id),
        )
        conn.commit()
        return {
            "status": "missing_target",
            "run_id": run_id,
            "step": step,
            "event_id": receipt.event_id,
            "event_type": "demo.target_missing",
            "error_detail": msg,
        }

    action_result = _run_step_action(conn, step)
    ev = EventEnvelope(
        type=step["expected_event"] or "demo.step_executed",
        occurred_at=now,
        recorded_at=now,
        producer="T01",
        actor_id="demo-guide",
        object_type="demo_step",
        object_id=step["step_id"],
        correlation_id=run_id,
        payload={
            "run_id": run_id,
            "scenario_id": step["scenario_id"],
            "step_id": step["step_id"],
            "step_order": step["step_order"],
            "route": step["route"],
            "target_id": step["target_id"],
            "is_mock": step["is_mock"],
            "linked_ids": step["linked_ids"],
            "action_result": action_result,
        },
        demo_flag=True,
    )
    receipt = event_bus.publish(conn, ev)
    conn.execute(
        """
        INSERT INTO demo_run_step_log (
            run_id, scenario_id, step_id, step_order, target_id, target_found,
            event_id, emitted_event_type, action_result_json, status, error_detail, executed_at
        ) VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, 'ok', NULL, ?)
        """,
        (
            run_id,
            step["scenario_id"],
            step["step_id"],
            step["step_order"],
            step["target_id"],
            receipt.event_id,
            ev.type,
            json.dumps(action_result, ensure_ascii=False),
            now,
        ),
    )

    is_last = step["step_order"] >= run_row["total_steps"]
    new_status = "completed" if is_last else "running"
    finished_at = now if is_last else None
    conn.execute(
        """
        UPDATE demo_run
        SET status = ?, current_step_order = ?, error_message = NULL, updated_at = ?, finished_at = COALESCE(?, finished_at)
        WHERE run_id = ?
        """,
        (new_status, step["step_order"], now, finished_at, run_id),
    )

    if is_last:
        done_ev = EventEnvelope(
            type="demo.scenario_completed",
            occurred_at=now,
            recorded_at=now,
            producer="T01",
            actor_id="demo-guide",
            object_type="demo_scenario",
            object_id=step["scenario_id"],
            correlation_id=run_id,
            payload={"run_id": run_id, "scenario_id": step["scenario_id"], "total_steps": run_row["total_steps"]},
            demo_flag=True,
        )
        event_bus.publish(conn, done_ev)

    conn.commit()
    return {
        "status": "ok",
        "run_status": new_status,
        "run_id": run_id,
        "step": step,
        "event_id": receipt.event_id,
        "event_type": ev.type,
        "action_result": action_result,
    }


def update_run_state(
    conn: sqlite3.Connection,
    run_id: str,
    status: str,
    current_step_order: int | None = None,
) -> dict[str, Any]:
    allowed = {"running", "paused", "completed", "exited", "error"}
    if status not in allowed:
        raise ValueError(f"Unsupported run status: {status}")
    row = conn.execute("SELECT * FROM demo_run WHERE run_id = ?", (run_id,)).fetchone()
    if not row:
        raise ValueError(f"Demo run not found: {run_id}")
    now = utc_now()
    step_order = current_step_order if current_step_order is not None else row["current_step_order"]
    finished_at = now if status in {"completed", "exited"} else row["finished_at"]
    conn.execute(
        """
        UPDATE demo_run
        SET status = ?, current_step_order = ?, updated_at = ?, finished_at = ?
        WHERE run_id = ?
        """,
        (status, step_order, now, finished_at, run_id),
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM demo_run WHERE run_id = ?", (run_id,)).fetchone()
    return _serialize_run(updated)


def list_runs(conn: sqlite3.Connection, limit: int = 20) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM demo_run ORDER BY started_at DESC LIMIT ?", (limit,)
    ).fetchall()
    result = []
    for r in rows:
        item = _serialize_run(r)
        logs = conn.execute(
            """
            SELECT log_id, step_id, step_order, target_id, target_found,
                   event_id, emitted_event_type, status, error_detail, executed_at
            FROM demo_run_step_log
            WHERE run_id = ?
            ORDER BY log_id ASC
            """,
            (r["run_id"],),
        ).fetchall()
        item["steps_log"] = [dict(l) for l in logs]
        result.append(item)
    return result


def reset_synthetic_demo(db_path: Path, event_bus: EventBus, seed_key: str = DEMO_SEED_KEY) -> dict[str, Any]:
    """Reset ONLY the synthetic demo SQLite DB reproducibly (never touches external/working data)."""
    init_db(db_path, force_reset=True)
    conn = connect(db_path)
    try:
        now = utc_now()
        ev = EventEnvelope(
            type="demo.synthetic_reset",
            occurred_at=now,
            recorded_at=now,
            producer="T01",
            actor_id="demo-guide",
            object_type="demo_database",
            object_id="demo.sqlite3",
            correlation_id=f"reset:{seed_key}",
            payload={"seed_key": seed_key, "synthetic_only": True, "working_data_touched": False},
            demo_flag=True,
        )
        receipt = event_bus.publish(conn, ev)
        conn.commit()
        sc_count = conn.execute("SELECT COUNT(*) AS c FROM demo_scenario").fetchone()["c"]
        return {
            "status": "reset_ok",
            "seed_key": seed_key,
            "synthetic_only": True,
            "working_data_touched": False,
            "scenarios_count": sc_count,
            "event_id": receipt.event_id,
        }
    finally:
        conn.close()


def _route_to_screen(route: str) -> tuple[str, str | None]:
    clean = (route or "#/consultations").lstrip("#/")
    if "?" in clean:
        path, qs = clean.split("?", 1)
        tab = None
        for part in qs.split("&"):
            if part.startswith("tab="):
                tab = part.split("=", 1)[1]
    else:
        path, tab = clean, None
    screen_map = {
        "consultations": ("consultations", None),
        "parser": ("parser", None),
        "legalbase": ("legalbase", None),
        "researcher": ("legalbase", None),
        "verifier": ("legalbase", None),
        "npa-diff": ("legalbase", None),
        "news": ("news", None),
        "factcheck": ("factcheck", None),
        "monitoring": ("monitoring", None),
        "tools": ("tools", None),
        "buffer": ("tools", None),
        "directories": ("tools", None),
        "query-builder": ("tools", None),
        "graphs": ("graphs", None),
        "editor": ("consultations", None),
        "materials": ("materials", None),
        "authoring": ("materials", None),
        "findings": ("materials", None),
        "skills": ("skills", None),
        "prompts": ("skills", "editor"),
        "playground": ("skills", "test"),
        "discussions": ("discussions", None),
        "interview": ("discussions", "interview"),
        "polyphony": ("discussions", "polyphony"),
        "surveys": ("discussions", "survey"),
        "feedback": ("discussions", "feedback"),
        "collector": ("collector", "overview"),
        "collector/sources": ("collector", "gateway"),
        "collector/observe": ("collector", "overview"),
        "collector/normalize": ("collector", "overview"),
        "collector/classify": ("collector", "overview"),
        "collector/extract": ("collector", "positions"),
        "collector/match": ("collector", "positions"),
        "collector/diagnose": ("collector", "shift"),
        "collector/research": ("collector", "shift"),
        "collector/history": ("collector", "history"),
        "collector/causal": ("collector", "history"),
        "collector/conflicts": ("collector", "positions"),
        "collector/hypotheses": ("collector", "shift"),
        "collector/questions": ("collector", "shift"),
        "collector/interview": ("collector", "walkthrough"),
        "collector/model": ("collector", "positions"),
        "collector/graphs": ("collector", "history"),
        "collector/quality": ("collector", "qa"),
        "collector/versions": ("collector", "overview"),
        "collector/snapshot": ("collector", "init"),
        "platform": ("platform", None),
        "architecture": ("architecture", "map"),
        "walkthrough": ("collector", "walkthrough"),
        "overlay:tour": ("consultations", None),
    }
    mapped_screen, mapped_tab = screen_map.get(path, ("architecture", "map"))
    return mapped_screen, tab or mapped_tab


def build_enriched_architecture_map() -> dict[str, Any]:
    """Build architecture map from MODULE_REGISTRY with navigable nodes and explained edges."""
    base = build_architecture_map()
    by_id = {m.id: m for m in MODULE_REGISTRY}

    enriched_nodes = []
    for node in base["nodes"]:
        m = by_id.get(node["id"])
        screen, tab = _route_to_screen(m.route if m else node.get("route", "#/architecture"))
        enriched_nodes.append({
            **node,
            "screen": screen,
            "tab": tab,
            "input_contract": m.input_contract if m else "",
            "output_contract": m.output_contract if m else "",
            "permissions": m.permissions if m else "",
            "events_emitted": list(m.events_emitted) if m else [],
            "events_consumed": list(m.events_consumed) if m else [],
            "notes": m.notes if m else "",
        })

    enriched_edges = []
    for edge in base["edges"]:
        src_id = edge["from"]
        dst_id = edge["to"]
        src = by_id.get(src_id)
        dst = by_id.get(dst_id)
        shared_events = []
        if src and dst:
            shared_events = sorted(set(src.events_emitted) & set(dst.events_consumed))
        limitation = (
            "Read-Only граница: источник не изменяется"
            if dst and dst.permissions.endswith(":ro")
            else ("Используется симуляция (mock)" if (src and src.status.value == "mock") or (dst and dst.status.value == "mock") else "Синтетический локальный контракт")
        )
        enriched_edges.append({
            **edge,
            "source": src_id,
            "target": dst_id,
            "contract": f"{src.output_contract} → {dst.input_contract}" if src and dst else "ModuleDependencyDTO",
            "event": shared_events[0] if shared_events else (src.events_emitted[0] if src and src.events_emitted else "direct_dependency"),
            "direction": f"{src_id} → {dst_id}",
            "limitation": limitation,
        })

    return {
        "total_nodes": len(enriched_nodes),
        "total_edges": len(enriched_edges),
        "nodes": enriched_nodes,
        "edges": enriched_edges,
        "summary": base.get("summary", {}),
    }
