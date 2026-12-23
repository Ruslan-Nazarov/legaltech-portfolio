"""End-to-end tests for GigaLegal_Demo_2026."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import init_db
from app.mcp_server import handle_jsonrpc_message
from app.server import create_app


class DemoFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "demo_test.sqlite3"
        init_db(self.db_path, force_reset=True)
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_health_and_static_ui(self) -> None:
        r = self.client.get("/api/v1/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

        idx = self.client.get("/")
        self.assertEqual(idx.status_code, 200)
        self.assertIn("Генезис юриста", idx.text)
        self.assertNotIn("Серпіліс", idx.text)

    def test_docx_export(self) -> None:
        resp = self.client.get("/api/v1/cases/DEMO-101/docx")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("wordprocessingml", resp.headers["content-type"])
        self.assertGreater(len(resp.content), 2000)

    def test_external_apply_requires_valid_api_key(self) -> None:
        missing = self.client.post(
            "/api/v1/external/apply",
            json={"profile_id": "expert-civil-zhkh", "query": "договор управления МКД"},
        )
        self.assertEqual(missing.status_code, 401)

        invalid = self.client.post(
            "/api/v1/external/apply",
            headers={"X-API-Key": "wrong-key"},
            json={"profile_id": "expert-civil-zhkh", "query": "договор управления МКД"},
        )
        self.assertEqual(invalid.status_code, 401)

        ok = self.client.post(
            "/api/v1/external/apply",
            headers={"X-API-Key": "demo-gigalegal-key"},
            json={"profile_id": "expert-civil-zhkh", "query": "договор управления МКД"},
        )
        self.assertEqual(ok.status_code, 200)

    def test_walkthrough_six_steps_and_needs_review(self) -> None:
        s1 = self.client.post("/api/v1/walkthrough/start", json={"scenario_id": "DEMO-101"})
        self.assertEqual(s1.status_code, 200)
        self.assertEqual(s1.json()["event"]["event_type"], "CONFLICT_DETECTED")

        expected_events = {
            2: "BITEMPORAL_CHECKED",
            3: "SELF_CHECK_DONE",
            4: "INTERVIEW_CAPTURED",
            5: "SHIFT_PACKAGED",
            6: "RELEASE_PUBLISHED",
        }
        for step_num, ev_type in expected_events.items():
            res = self.client.post(
                "/api/v1/walkthrough/step",
                json={"scenario_id": "DEMO-101", "step": step_num},
            )
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["event"]["event_type"], ev_type)
            if step_num == 5:
                self.assertEqual(res.json()["data"]["skill_version"], "v1.1")
                self.assertIn("+", res.json()["data"]["diff_text"])

        events_resp = self.client.get("/api/v1/events").json()
        event_types = {e["event_type"] for e in events_resp["events"]}
        self.assertTrue(
            {
                "CONFLICT_DETECTED",
                "BITEMPORAL_CHECKED",
                "SELF_CHECK_DONE",
                "INTERVIEW_CAPTURED",
                "SHIFT_PACKAGED",
                "RELEASE_PUBLISHED",
            }.issubset(event_types)
        )

        st = self.client.get("/api/v1/state?profile_id=expert-civil-zhkh").json()
        pos_map = {p["position_id"]: p["status"] for p in st["positions"]}
        self.assertEqual(pos_map["POS-001"], "needs_review")
        self.assertEqual(pos_map["POS-002"], "needs_review")
        self.assertEqual(pos_map["POS-S101"], "confirmed")

    def test_mcp_fetch_shift(self) -> None:
        resp = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 42,
                "method": "tools/call",
                "params": {"name": "fetch_shift", "arguments": {"shift_id": "SHIFT-101"}},
            },
            db_path=self.db_path,
        )
        self.assertIsNotNone(resp)
        self.assertFalse(resp["result"]["isError"])
        payload = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(payload["shift"]["shift_id"], "SHIFT-101")
        self.assertEqual(payload["shift"]["valid_time"], "2026-06-15")
        self.assertEqual(payload["shift"]["recorded_time"], "2026-05-02")
        self.assertIn("warrant", payload["shift"])
        self.assertIn("diagnostic_questions", payload["shift"])

    def test_multi_channel_extraction_and_multi_profile_lifecycle(self) -> None:
        st = self.client.get("/api/v1/state").json()
        self.assertEqual(len(st["profiles"]), 2)
        self.assertEqual(len(st["cases"]), 4)
        self.assertEqual(st["profile"]["current_version"], "v1.0")

        calc = self.client.post(
            "/api/v1/calculate",
            json={
                "principal": "1500000.00",
                "days": 45,
                "annual_rate_pct": "21.00",
                "penalty_daily_pct": "0.10",
            },
        )
        self.assertEqual(calc.status_code, 200)
        self.assertEqual(calc.json()["contractual_penalty"], "67500.00")

        suggested = st["cases"][0]["suggested_edit"]
        ext = self.client.post(
            "/api/v1/cases/DEMO-101/extract-position",
            json={"lawyer_answer": suggested},
        )
        self.assertEqual(ext.status_code, 200)
        pos_id = ext.json()["position_id"]

        iv = self.client.post(
            "/api/v1/positions/from-interview",
            json={
                "profile_id": "expert-civil-zhkh",
                "question": "Как толковать отказ УО без решения ОСС?",
                "answer": "Применять ст. 162 ЖК РФ и принцип добросовестности.",
            },
        )
        self.assertEqual(iv.status_code, 200)
        self.assertEqual(iv.json()["source_channel"], "interview")

        pub = self.client.post(
            "/api/v1/positions/from-publication",
            json={
                "profile_id": "expert-civil-zhkh",
                "pub_title": "Практикум по ЖК РФ",
                "excerpt": "Радиатор без запорных кранов требует проверки доказательств.",
            },
        )
        self.assertEqual(pub.status_code, 200)
        self.assertEqual(pub.json()["source_channel"], "publication")

        conf = self.client.post(f"/api/v1/positions/{pos_id}/status", json={"status": "confirmed"})
        self.assertEqual(conf.status_code, 200)

        comp = self.client.post(
            "/api/v1/skills/compile",
            json={"profile_id": "expert-civil-zhkh", "changelog": "Добавлена позиция из правки"},
        )
        self.assertEqual(comp.status_code, 200)
        self.assertEqual(comp.json()["version"], "v1.1")
        self.assertIn("+", comp.json()["diff_text"])

        api_44 = self.client.post(
            "/api/v1/external/apply",
            headers={"X-API-Key": "demo-gigalegal-key"},
            json={
                "profile_id": "expert-procurement-44fz",
                "query": "Поставщик по 44-ФЗ просрочил, подлежит ли неустойка списанию по ПП 783?",
                "client_name": "GigaLegal-44FZ-Test",
            },
        )
        self.assertEqual(api_44.status_code, 200)
        self.assertEqual(api_44.json()["matched_positions"][0]["position_id"], "POS-441")

        mon = self.client.post("/api/v1/monitor/simulate-nla", json={"target_position_id": "POS-001"})
        self.assertEqual(mon.status_code, 200)
        self.assertEqual(mon.json()["status"], "needs_review")

        init_msg = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"}, db_path=self.db_path)
        self.assertEqual(init_msg["result"]["protocolVersion"], "2025-11-25")

        call_msg = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "search_legal_positions",
                    "arguments": {
                        "profile_id": "expert-civil-zhkh",
                        "query": "Договор управления МКД является ли публичным без решения ОСС?",
                    },
                },
            },
            db_path=self.db_path,
        )
        self.assertFalse(call_msg["result"]["isError"])
        self.assertIn(pos_id, call_msg["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
