"""Stage 08 integration and end-to-end acceptance tests for GigaLegal_Demo_2026."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.demo_service import build_enriched_architecture_map
from app.migrations import list_applied_migrations
from app.registry import MOCK_REGISTRY, MODULE_REGISTRY, build_architecture_map
from app.server import DEMO_API_KEY, create_app


class Stage08AcceptanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "demo_stage08.sqlite3"
        init_db(self.db_path, force_reset=True)
        self.client = TestClient(create_app(self.db_path))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_migrations_registry_and_enriched_architecture_map(self) -> None:
        conn = connect(self.db_path)
        try:
            versions = [r["version"] for r in list_applied_migrations(conn)]
            self.assertEqual(versions, ["001", "002", "003", "004", "005", "006", "007", "008"])
            self.assertEqual(conn.execute("PRAGMA journal_mode").fetchone()[0].lower(), "wal")
            self.assertEqual(conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        finally:
            conn.close()

        arch = build_architecture_map()
        enriched = build_enriched_architecture_map()
        self.assertEqual(len(MODULE_REGISTRY), 56)
        self.assertEqual(len(arch["nodes"]), 56)
        self.assertEqual(len(arch["edges"]), 88)
        self.assertEqual(len(enriched["nodes"]), 56)
        self.assertEqual(len(enriched["edges"]), 88)
        self.assertEqual(len(MOCK_REGISTRY), 12)

        for edge in enriched["edges"]:
            self.assertIn("source", edge)
            self.assertIn("target", edge)
            self.assertIn("contract", edge)
            self.assertIn("event", edge)

    def test_e2e_parser_and_calculator_to_consultation(self) -> None:
        parse_res = self.client.post(
            "/api/v1/workplace/parser",
            json={
                "case_id": "DEMO-101",
                "input_text": "УО изменила порядок начислений без решения ОСС, собственник требует перерасчёт по ст. 162 ЖК РФ.",
            },
        )
        self.assertEqual(parse_res.status_code, 200, parse_res.text)
        parse_data = parse_res.json()
        self.assertIn("levels", parse_data)
        self.assertGreaterEqual(len(parse_data["levels"]), 8)

        calc_res = self.client.post(
            "/api/v1/tools/calculate",
            json={
                "case_id": "DEMO-101",
                "calc_type": "penalty_395",
                "params": {
                    "principal": "100000.00",
                    "days": 30,
                    "annual_rate_pct": "21.00",
                },
            },
        )
        self.assertEqual(calc_res.status_code, 200, calc_res.text)
        self.assertIn("result", calc_res.json())

        case_res = self.client.get("/api/v1/cases/DEMO-101/versions")
        self.assertEqual(case_res.status_code, 200)

    def test_e2e_news_to_factcheck_to_research(self) -> None:
        news_res = self.client.post(
            "/api/v1/information/news",
            json={
                "title": "Приёмка Stage 08: обзор практики по ст. 162 ЖК РФ",
                "source": "Синтетический обзор",
                "topic": "ЖКХ",
                "summary": "ВС РФ уточнил пределы свободы договора управления МКД.",
            },
        )
        self.assertEqual(news_res.status_code, 200, news_res.text)
        article_id = news_res.json()["article_id"]

        fc_res = self.client.post(
            "/api/v1/information/factcheck",
            json={
                "article_id": article_id,
                "material_title": "Приёмка Stage 08: обзор практики по ст. 162 ЖК РФ",
                "claims": ["Договор управления МКД перестал считаться строго публичным"],
            },
        )
        self.assertEqual(fc_res.status_code, 200, fc_res.text)
        self.assertIn("verdict", fc_res.json())

        research_res = self.client.post(
            "/api/v1/legal/research",
            json={
                "title": "Проверка выводов по новости Stage 08",
                "problem": "Требуется ли пересмотр POS-002?",
                "source_type": "news",
                "source_id": article_id,
            },
        )
        self.assertEqual(research_res.status_code, 200, research_res.text)

    def test_e2e_monitoring_to_research_and_needs_review(self) -> None:
        mon_res = self.client.post(
            "/api/v1/monitor/changes",
            json={
                "title": "Проект поправок к ПП РФ № 92 (Stage 08 test)",
                "effective_date": "2027-01-01",
                "transitional_note": "Уточнение порядка перерасчёта КР на СОИ",
                "linked_position_ids": ["POS-001"],
            },
        )
        self.assertEqual(mon_res.status_code, 200, mon_res.text)
        data = mon_res.json()
        self.assertIn("research_task_id", data)

    def test_e2e_skill_playground_feedback(self) -> None:
        items_res = self.client.get("/api/v1/instructions/items")
        self.assertEqual(items_res.status_code, 200)
        items = items_res.json()["items"]
        self.assertGreater(len(items), 0)
        item_id = items[0]["item_id"]

        ver_res = self.client.post(
            f"/api/v1/instructions/items/{item_id}/versions",
            json={
                "body_text": "Уточнённая версия инструкции (Stage 08 acceptance test).",
                "structure_note": "Проверка сквозной цепочки W16→W18→W23",
                "provenance": "author",
                "approve": True,
            },
        )
        self.assertEqual(ver_res.status_code, 200, ver_res.text)
        new_ver = ver_res.json()["version_no"]

        ab_res = self.client.post(
            "/api/v1/playground/ab",
            json={
                "item_id": item_id,
                "question": "Является ли договор управления МКД публичным договором?",
                "version_a": 1,
                "version_b": new_ver,
                "lawyer_score": "v2_better",
            },
        )
        self.assertEqual(ab_res.status_code, 200, ab_res.text)

        fb_res = self.client.post(
            "/api/v1/feedback/entries",
            json={
                "source_role": "lawyer_to_ai",
                "target_type": "skill",
                "target_id": item_id,
                "comment": "Принята формулировка vB с оговоркой об ОСС.",
                "reaction": "instruction_change",
            },
        )
        self.assertEqual(fb_res.status_code, 200, fb_res.text)

    def test_e2e_security_boundaries_and_draft_isolation(self) -> None:
        # 1. External API requires valid X-API-Key
        no_key = self.client.post(
            "/api/v1/external/apply",
            json={"profile_id": "expert-civil-zhkh", "query": "Тест"},
        )
        self.assertEqual(no_key.status_code, 401)

        bad_key = self.client.post(
            "/api/v1/external/apply",
            headers={"X-API-Key": "wrong-key"},
            json={"profile_id": "expert-civil-zhkh", "query": "Тест"},
        )
        self.assertEqual(bad_key.status_code, 401)

        ok_key = self.client.post(
            "/api/v1/external/apply",
            headers={"X-API-Key": DEMO_API_KEY},
            json={"profile_id": "expert-civil-zhkh", "query": "Договор управления МКД"},
        )
        self.assertEqual(ok_key.status_code, 200)

        # 2. Collector Read-Only enforcement: modifying/deleting source content rejected
        sources = self.client.get("/api/v1/collector/sources").json()["sources"]
        self.assertGreater(len(sources), 0)
        src_id = sources[0]["source_id"]
        put_res = self.client.put(f"/api/v1/collector/sources/{src_id}/content", json={"content_text": "hack"})
        self.assertEqual(put_res.status_code, 403)
        del_res = self.client.delete(f"/api/v1/collector/sources/{src_id}")
        self.assertEqual(del_res.status_code, 403)

        # 3. Draft package hidden from external platform & blocked from compilation
        ext_pkgs = self.client.get("/api/v1/output/external/packages").json()["packages"]
        ext_ids = {p["package_id"] for p in ext_pkgs}
        self.assertNotIn("PKG-ZHKH-DRAFT-01", ext_ids)

        compile_draft = self.client.post(
            "/api/v1/output/packages/PKG-ZHKH-DRAFT-01/compile",
            json={},
        )
        self.assertIn(compile_draft.status_code, (400, 409, 422))

        # 4. Disabling observation works cleanly
        toggle_off = self.client.patch(
            "/api/v1/collector/settings",
            json={"paused": True},
        )
        self.assertEqual(toggle_off.status_code, 200, toggle_off.text)
        self.assertTrue(toggle_off.json()["paused"])

        # 5. Architecture security endpoint declares synthetic-only isolation
        sec = self.client.get("/api/v1/architecture/security").json()
        self.assertFalse(sec.get("client_archives_connected", True))

    def test_e2e_all_13_demo_scenarios_and_repeatable_reset(self) -> None:
        scenarios = self.client.get("/api/v1/demo-engine/scenarios").json()["scenarios"]
        self.assertEqual(len(scenarios), 13)
        total_steps = 0
        for sc in scenarios:
            run_res = self.client.post(
                "/api/v1/demo-engine/runs/start",
                json={"scenario_id": sc["scenario_id"], "mode": "manual"},
            )
            self.assertEqual(run_res.status_code, 200, run_res.text)
            run_id = run_res.json()["run"]["run_id"]
            detail = self.client.get(f"/api/v1/demo-engine/scenarios/{sc['scenario_id']}").json()
            for step in detail["steps"]:
                step_res = self.client.post(
                    f"/api/v1/demo-engine/runs/{run_id}/step",
                    json={"step_id": step["step_id"], "target_found": True},
                )
                self.assertEqual(step_res.status_code, 200, step_res.text)
                total_steps += 1
        self.assertEqual(total_steps, 50)

        # Repeatable synthetic reset preserves isolation
        reset_1 = self.client.post("/api/v1/demo-engine/reset", json={"confirm": True})
        self.assertEqual(reset_1.status_code, 200, reset_1.text)
        self.assertFalse(reset_1.json().get("working_data_touched", True))

        reset_2 = self.client.post("/api/v1/demo-engine/reset", json={"confirm": True})
        self.assertEqual(reset_2.status_code, 200, reset_2.text)
        self.assertEqual(reset_2.json().get("seed_key"), "gigalegal-demo-2026-v2")


if __name__ == "__main__":
    unittest.main()
