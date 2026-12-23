"""Stage 02 acceptance tests: W01–W15, W24–W26, event persistence, and migration 003."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.event_bus import list_domain_events
from app.migrations import apply_migrations, list_applied_migrations, rollback_to
from app.server import create_app


class Stage02WorkplaceTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "stage02_test.sqlite3"
        init_db(self.db_path, force_reset=True)
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _event_types(self) -> set[str]:
        conn = connect(self.db_path)
        try:
            return {e["type"] for e in list_domain_events(conn, limit=100)}
        finally:
            conn.close()

    def test_end_to_end_consultation_flow(self) -> None:
        p = self.client.post(
            "/api/v1/workplace/parser",
            json={"case_id": "DEMO-101", "input_text": "УО отказалась заключить договор управления МКД без решения ОСС."},
        )
        self.assertEqual(p.status_code, 200)
        self.assertEqual(len(p.json()["levels"]), 10)

        c = self.client.post(
            "/api/v1/tools/calculate",
            json={"case_id": "DEMO-101", "calc_type": "penalty_395", "params": {"principal": "1000000.00", "days": 10}},
        )
        self.assertEqual(c.status_code, 200)
        self.assertEqual(c.json()["mode"], "real")
        self.assertEqual(c.json()["result"]["contractual_penalty"], "10000.00")

        v = self.client.post(
            "/api/v1/legal/verify",
            json={"case_id": "DEMO-101", "references": ["ЖК РФ, ст. 162", "ГК РФ, ст. 426"]},
        )
        self.assertEqual(v.status_code, 200)
        self.assertEqual(v.json()["mode"], "mock")

        ver1 = self.client.post(
            "/api/v1/cases/DEMO-101/versions",
            json={"answer_text": "Первая редакция ответа юриста", "change_note": "черновик v1"},
        )
        self.assertEqual(ver1.status_code, 200)
        self.assertEqual(ver1.json()["version_no"], 1)

        fb = self.client.post(
            "/api/v1/communication/feedback",
            json={"case_id": "DEMO-101", "target_type": "case", "target_id": "DEMO-101", "comment": "Проверено экспертом"},
        )
        self.assertEqual(fb.status_code, 200)

        ev_types = self._event_types()
        self.assertTrue({"case.parsed", "tool.executed", "case.edited", "case.feedback_recorded"}.issubset(ev_types))

    def test_news_factcheck_research_chain(self) -> None:
        n1 = self.client.post(
            "/api/v1/information/news",
            json={
                "title": "Уникальная демо-новость по МКД 2026",
                "summary": "Проверка дедупликации и кластеризации.",
                "claim_to_check": "Суды полностью запретили применение ГК РФ",
            },
        )
        self.assertEqual(n1.status_code, 200)
        self.assertFalse(n1.json()["duplicate"])
        aid = n1.json()["article_id"]

        # Duplicate ingest must not create a second row
        n2 = self.client.post(
            "/api/v1/information/news",
            json={"title": "Уникальная демо-новость по МКД 2026", "summary": "Повтор"},
        )
        self.assertEqual(n2.status_code, 200)
        self.assertTrue(n2.json()["duplicate"])
        self.assertEqual(n2.json()["article_id"], aid)

        fc = self.client.post(
            "/api/v1/information/factcheck",
            json={"article_id": aid, "material_title": "Демо фактчек", "claims": ["Суды полностью запретили ГК РФ"]},
        )
        self.assertEqual(fc.status_code, 200)
        self.assertEqual(fc.json()["verdict"], "partially_inaccurate")
        self.assertEqual(fc.json()["mode"], "mock")

        rt = self.client.post(
            "/api/v1/legal/research",
            json={"source_type": "factcheck", "source_id": fc.json()["factcheck_id"], "problem": "Проверить границы применения ГК РФ к МКД"},
        )
        self.assertEqual(rt.status_code, 200)

        ev_types = self._event_types()
        self.assertTrue({"news.discovered", "factcheck.completed", "research.created"}.issubset(ev_types))

    def test_law_change_creates_research_task(self) -> None:
        r = self.client.post(
            "/api/v1/monitor/changes",
            json={
                "doc_id": "DOC-JK-156",
                "title": "Демо-изменение порядка перерасчёта КР на СОИ",
                "effective_date": "2027-01-01",
                "linked_case_ids": ["DEMO-102"],
                "linked_position_ids": ["POS-001"],
                "linked_skill_ids": ["expert-civil-zhkh"],
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["research_task_id"].startswith("RES-"))
        self.assertTrue({"law.changed", "research.created"}.issubset(self._event_types()))

    def test_legal_base_and_edition_diff(self) -> None:
        docs = self.client.get("/api/v1/legal/documents?category=norm&q=162")
        self.assertEqual(docs.status_code, 200)
        self.assertTrue(docs.json()["synthetic_corpus"])
        self.assertGreaterEqual(len(docs.json()["documents"]), 1)

        diff = self.client.get("/api/v1/legal/diff/DOC-JK-162")
        self.assertEqual(diff.status_code, 200)
        self.assertTrue(diff.json()["synthetic_flag"])
        self.assertIn("-", diff.json()["diff_text"])
        self.assertIn("+", diff.json()["diff_text"])

    def test_graphs_all_five_types_and_source_filter(self) -> None:
        g = self.client.get("/api/v1/graphs")
        self.assertEqual(g.status_code, 200)
        self.assertEqual(len(g.json()["available_types"]), 5)
        self.assertGreaterEqual(len(g.json()["nodes"]), 10)

        gf = self.client.get("/api/v1/graphs?graph_type=historical&q=SHIFT-101")
        self.assertEqual(gf.status_code, 200)
        self.assertGreaterEqual(len(gf.json()["edges"]), 1)

    def test_calculators_and_buffer(self) -> None:
        for ct, params in [
            ("deadline_calendar", {"start_date": "2026-12-01", "days": 10}),
            ("deadline_working", {"start_date": "2026-12-01", "days": 5}),
            ("deadline_procedural", {"start_date": "2026-12-04", "days": 1}),
            ("limitation", {"start_date": "2024-01-15", "years": 3}),
            ("oss_quorum", {"total_area": "10000", "voted_area": "5500"}),
            ("zhkh_soi", {"norm_volume": "100", "odpu_volume": "130", "tariff": "5.00"}),
        ]:
            r = self.client.post("/api/v1/tools/calculate", json={"calc_type": ct, "params": params})
            self.assertEqual(r.status_code, 200, f"failed calc {ct}: {r.text}")

        buf = self.client.post(
            "/api/v1/tools/buffer",
            json={"original_text": "Договор   управления\nпере-\nнос  ст. 162 ЖК РФ", "profile_name": "legal_requisites"},
        )
        self.assertEqual(buf.status_code, 200)
        self.assertIn("перенос", buf.json()["cleaned_text"])
        self.assertIn("-", buf.json()["diff_text"])

        dirs = self.client.get("/api/v1/tools/directories")
        self.assertEqual(dirs.status_code, 200)
        self.assertGreaterEqual(len(dirs.json()["entries"]), 4)

    def test_documents_and_findings_versioning(self) -> None:
        d1 = self.client.post(
            "/api/v1/authoring/documents",
            json={"title": "Заключение демо", "body_text": "Черновик 1", "doc_kind": "document"},
        )
        self.assertEqual(d1.status_code, 200)
        doc_id = d1.json()["doc_id"]
        self.assertEqual(d1.json()["version_no"], 1)

        d2 = self.client.post(
            "/api/v1/authoring/documents",
            json={"doc_id": doc_id, "title": "Заключение демо", "body_text": "Черновик 2", "doc_kind": "document"},
        )
        self.assertEqual(d2.status_code, 200)
        self.assertEqual(d2.json()["version_no"], 2)

        f = self.client.post(
            "/api/v1/authoring/findings",
            json={"title": "Находка 2", "body_text": "Связь между DEMO-101 и POS-002", "provenance": "DEMO-101"},
        )
        self.assertEqual(f.status_code, 200)
        self.assertTrue({"document.created", "document.updated", "document.finding_recorded"}.issubset(self._event_types()))

    def test_migration_003_reversible(self) -> None:
        conn = connect(self.db_path)
        try:
            self.assertTrue({"001", "002", "003"}.issubset({m["version"] for m in list_applied_migrations(conn)}))
            rolled = rollback_to(conn, "002")
            self.assertIn("003", rolled)
            self.assertEqual([m["version"] for m in list_applied_migrations(conn)], ["001", "002"])
            reapplied = apply_migrations(conn)
            self.assertIn("003", reapplied)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
