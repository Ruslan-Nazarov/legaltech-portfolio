"""Tests for Stage 07: Demo Engine (OVERVIEW + D01–D12, migration 008, enriched arch map)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.demo_seed import DEMO_SEED_KEY
from app.migrations import apply_migrations, list_applied_migrations, rollback_to
from app.server import create_app


class Stage07DemoEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "demo_s07.sqlite3"
        init_db(self.db_path, force_reset=True)
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_all_13_scenarios_and_step_contracts(self) -> None:
        r = self.client.get("/api/v1/demo-engine/scenarios")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["seed_key"], DEMO_SEED_KEY)
        ids = {s["scenario_id"] for s in data["scenarios"]}
        expected = {"OVERVIEW"} | {f"D{i:02d}" for i in range(1, 13)}
        self.assertEqual(ids, expected)

        required_step_keys = {
            "step_id", "scenario_id", "step_order", "route", "screen", "target_id",
            "title", "explanation", "action_kind", "expected_event", "expected_state",
            "duration_ms", "transition_condition", "is_mock", "linked_ids",
        }
        for sc_id in sorted(expected):
            dr = self.client.get(f"/api/v1/demo-engine/scenarios/{sc_id}")
            self.assertEqual(dr.status_code, 200)
            sc = dr.json()
            self.assertGreaterEqual(len(sc["steps"]), 2, f"{sc_id} must have >= 2 steps")
            for idx, st in enumerate(sc["steps"], start=1):
                self.assertTrue(required_step_keys.issubset(st.keys()))
                self.assertEqual(st["step_order"], idx)
                self.assertTrue(st["target_id"])

    def test_run_emits_real_events_and_executes_calc_action(self) -> None:
        start_r = self.client.post(
            "/api/v1/demo-engine/runs/start",
            json={"scenario_id": "D09", "mode": "manual"},
        )
        self.assertEqual(start_r.status_code, 200)
        run_id = start_r.json()["run"]["run_id"]
        steps = start_r.json()["scenario"]["steps"]

        # Step 1 runs real Decimal calculation
        s1 = self.client.post(
            f"/api/v1/demo-engine/runs/{run_id}/step",
            json={"step_id": steps[0]["step_id"], "target_found": True},
        )
        self.assertEqual(s1.status_code, 200)
        p1 = s1.json()
        self.assertEqual(p1["status"], "ok")
        self.assertEqual(p1["event_type"], "demo.step_executed")
        self.assertEqual(p1["action_result"]["action"], "run_calc")
        self.assertIn("contractual_penalty", p1["action_result"]["result"])
        self.assertIn("interest_395", p1["action_result"]["result"])
        self.assertIn("combined_if_cumulative", p1["action_result"]["result"])

        # Step 2 completes the run and emits demo.scenario_completed
        s2 = self.client.post(
            f"/api/v1/demo-engine/runs/{run_id}/step",
            json={"step_id": steps[1]["step_id"], "target_found": True},
        )
        self.assertEqual(s2.status_code, 200)
        self.assertEqual(s2.json()["run_status"], "completed")

        ev_r = self.client.get(f"/api/v1/domain-events?correlation_id={run_id}")
        self.assertEqual(ev_r.status_code, 200)
        ev_types = [e["type"] for e in ev_r.json()["events"]]
        self.assertIn("demo.step_executed", ev_types)
        self.assertIn("demo.scenario_completed", ev_types)

    def test_missing_target_is_explicitly_logged_not_skipped(self) -> None:
        start_r = self.client.post(
            "/api/v1/demo-engine/runs/start",
            json={"scenario_id": "D01", "mode": "auto"},
        )
        run_id = start_r.json()["run"]["run_id"]
        step_id = start_r.json()["scenario"]["steps"][0]["step_id"]

        mr = self.client.post(
            f"/api/v1/demo-engine/runs/{run_id}/step",
            json={
                "step_id": step_id,
                "target_found": False,
                "error_detail": "Missing [data-tour='mat-main']",
            },
        )
        self.assertEqual(mr.status_code, 200)
        self.assertEqual(mr.json()["status"], "missing_target")
        self.assertEqual(mr.json()["event_type"], "demo.target_missing")

        runs = self.client.get("/api/v1/demo-engine/runs").json()["runs"]
        run = next(r for r in runs if r["run_id"] == run_id)
        self.assertEqual(run["status"], "error")
        self.assertEqual(run["steps_log"][0]["status"], "missing_target")
        self.assertFalse(run["steps_log"][0]["target_found"])

    def test_pause_exit_and_reproducible_reset(self) -> None:
        start_r = self.client.post(
            "/api/v1/demo-engine/runs/start",
            json={"scenario_id": "OVERVIEW", "mode": "auto"},
        )
        run_id = start_r.json()["run"]["run_id"]

        p_r = self.client.post(
            f"/api/v1/demo-engine/runs/{run_id}/state",
            json={"status": "paused", "current_step_order": 2},
        )
        self.assertEqual(p_r.status_code, 200)
        self.assertEqual(p_r.json()["status"], "paused")

        e_r = self.client.post(
            f"/api/v1/demo-engine/runs/{run_id}/state",
            json={"status": "exited", "current_step_order": 2},
        )
        self.assertEqual(e_r.status_code, 200)
        self.assertEqual(e_r.json()["status"], "exited")

        reset_r = self.client.post("/api/v1/demo-engine/reset", json={"seed_key": DEMO_SEED_KEY})
        self.assertEqual(reset_r.status_code, 200)
        rp = reset_r.json()
        self.assertEqual(rp["status"], "reset_ok")
        self.assertTrue(rp["synthetic_only"])
        self.assertFalse(rp["working_data_touched"])
        self.assertEqual(rp["scenarios_count"], 13)

        # Runs table cleared cleanly on reproducible reset
        runs_after = self.client.get("/api/v1/demo-engine/runs").json()["runs"]
        self.assertEqual(len(runs_after), 0)

    def test_enriched_architecture_map_from_registry(self) -> None:
        r = self.client.get("/api/v1/demo-engine/architecture-map")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["total_nodes"], 56)
        self.assertGreater(data["total_edges"], 50)
        for node in data["nodes"]:
            self.assertIn("screen", node)
            self.assertTrue(node["screen"])
        for edge in data["edges"]:
            self.assertIn("contract", edge)
            self.assertIn("event", edge)
            self.assertIn("direction", edge)
            self.assertIn("limitation", edge)

    def test_migration_008_reversible(self) -> None:
        conn = connect(self.db_path)
        try:
            vers = [m["version"] for m in list_applied_migrations(conn)]
            self.assertIn("008", vers)

            rolled = rollback_to(conn, "007")
            self.assertIn("008", rolled)
            tables = {
                r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
            self.assertNotIn("demo_scenario", tables)
            self.assertNotIn("demo_run", tables)

            reapplied = apply_migrations(conn)
            self.assertIn("008", reapplied)
            tables2 = {
                r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
            self.assertIn("demo_scenario", tables2)
            self.assertIn("demo_step", tables2)
            self.assertIn("demo_run", tables2)
            self.assertIn("demo_run_step_log", tables2)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
