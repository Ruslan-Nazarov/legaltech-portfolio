"""Automated tests for Stage 04 Collector & Read-Only Gateway (C01-C15, C18, C16-C20 contracts)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

DEPS_DIR = Path(__file__).resolve().parent.parent.parent / "zhkh_AI" / "experiments" / "workplace_integration" / ".deps"
if DEPS_DIR.exists() and str(DEPS_DIR) not in sys.path:
    sys.path.insert(0, str(DEPS_DIR))

from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.migrations import list_applied_migrations, rollback_to
from app.server import create_app


class Stage04CollectorTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "stage04.sqlite3"
        init_db(self.db_path, force_reset=True)
        self.client = TestClient(create_app(self.db_path))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_migration_005_applied_and_reversible(self) -> None:
        conn = connect(self.db_path)
        try:
            vers = [m["version"] for m in list_applied_migrations(conn)]
            self.assertIn("005", vers)
            rolled = rollback_to(conn, "004")
            self.assertIn("005", rolled)
            vers_after = [m["version"] for m in list_applied_migrations(conn)]
            self.assertEqual(vers_after, ["001", "002", "003", "004"])
        finally:
            conn.close()

    def test_full_acceptance_pipeline_and_deduplication(self) -> None:
        payload = {
            "profile_id": "expert-civil-zhkh",
            "source_type": "consultation_edit",
            "origin_module": "W01",
            "author_id": "expert-civil-zhkh",
            "content_ref": "workplace_case:DEMO-101#rev-test",
            "content_text": (
                "Правка консультации: договор управления МКД не является публичным договором "
                "(ст. 426 ГК РФ), условия утверждает ОСС (ст. 162 ЖК РФ)."
            ),
            "shift_id": "SHIFT-101",
            "valid_time": "2026-06-15",
            "recorded_time": "2026-05-02",
        }
        r1 = self.client.post("/api/v1/collector/sources/ingest", json=payload)
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()
        self.assertFalse(d1["duplicate"])
        self.assertEqual(d1["confirmation_status"], "unconfirmed")
        self.assertEqual(d1["shift_id"], "SHIFT-101")
        for expected in (
            "source.discovered",
            "source.normalized",
            "source.classified",
            "knowledge.extracted",
            "knowledge.matched",
            "professional_event.detected",
            "research.started",
            "hypothesis.created",
            "evidence.added",
            "collector_question.created",
        ):
            self.assertIn(expected, d1["events_emitted"])

        # Verify persisted in DB & domain_event bus
        ev_res = self.client.get("/api/v1/domain-events?limit=50").json()
        ev_types = {e["type"] for e in ev_res["events"]}
        self.assertIn("professional_event.detected", ev_types)
        self.assertIn("research.started", ev_types)
        self.assertIn("collector_question.created", ev_types)

        # Duplicate intake must NOT create a new event
        r2 = self.client.post("/api/v1/collector/sources/ingest", json=payload)
        self.assertEqual(r2.status_code, 200)
        self.assertTrue(r2.json()["duplicate"])
        self.assertEqual(r2.json()["events_emitted"], [])

        # Answer question -> collector_question.answered
        q_id = d1["question_id"]
        ans = self.client.post(
            f"/api/v1/collector/questions/{q_id}/answer",
            json={"answer_text": "Да, подтверждаю квалификацию с учётом решения ОСС."},
        )
        self.assertEqual(ans.status_code, 200)
        self.assertEqual(ans.json()["status"], "answered")

        # Anti-redundancy: same question text on a new source must be skipped
        payload2 = {
            **payload,
            "content_ref": "workplace_case:DEMO-101#rev-test-2",
            "content_text": payload["content_text"] + " Дополнение 2.",
            "force_question_text": ans.json()["question_text"],
        }
        r3 = self.client.post("/api/v1/collector/sources/ingest", json=payload2)
        self.assertEqual(r3.status_code, 200)
        self.assertTrue(r3.json()["question_skipped_as_known"])
        self.assertIsNone(r3.json()["question_id"])

    def test_readonly_enforcement_and_quality_and_contracts(self) -> None:
        sources = self.client.get("/api/v1/collector/sources").json()["sources"]
        self.assertGreaterEqual(len(sources), 1)
        src_id = sources[0]["source_id"]

        # Attempt to mutate or delete source MUST return HTTP 403
        r_put = self.client.put(
            f"/api/v1/collector/sources/{src_id}/content",
            json={"content_text": "hack"},
        )
        self.assertEqual(r_put.status_code, 403)
        r_del = self.client.delete(f"/api/v1/collector/sources/{src_id}")
        self.assertEqual(r_del.status_code, 403)

        # Toggle enabled is gateway config (allowed)
        r_off = self.client.patch(
            f"/api/v1/collector/sources/{src_id}/enabled",
            json={"enabled": False},
        )
        self.assertEqual(r_off.status_code, 200)
        self.assertEqual(r_off.json()["enabled"], 0)

        # Quality report C18 records blocked Read-Only attempts
        q = self.client.get("/api/v1/collector/quality")
        self.assertEqual(q.status_code, 200)
        self.assertGreaterEqual(q.json()["readonly_violations_blocked"], 2)

        # C16-C20 contracts endpoint
        c = self.client.get("/api/v1/collector/contracts/c16-c20")
        self.assertEqual(c.status_code, 200)
        ids = [item["id"] for item in c.json()["contracts"]]
        self.assertEqual(ids, ["C16", "C17", "C18", "C19", "C20"])

    def test_chat_and_settings_and_hypothesis_evidence(self) -> None:
        # Chat persistence & voice_mock
        chat_post = self.client.post(
            "/api/v1/collector/chat",
            json={"content": "Проверка статуса", "modality": "voice_mock"},
        )
        self.assertEqual(chat_post.status_code, 200)
        chat_get = self.client.get("/api/v1/collector/chat").json()
        self.assertGreaterEqual(len(chat_get["messages"]), 3)

        # Settings update (auto_open, intervention_level, paused)
        s = self.client.patch(
            "/api/v1/collector/settings",
            json={"intervention_level": "silent", "auto_open": True, "paused": False},
        )
        self.assertEqual(s.status_code, 200)
        self.assertEqual(s.json()["intervention_level"], "silent")
        self.assertEqual(s.json()["auto_open"], 1)

        # Add evidence to seeded hypothesis
        hyps = self.client.get("/api/v1/collector/hypotheses").json()["hypotheses"]
        self.assertGreaterEqual(len(hyps), 1)
        h_id = hyps[0]["hypothesis_id"]
        ev_add = self.client.post(
            f"/api/v1/collector/hypotheses/{h_id}/evidence",
            json={"side": "against", "text": "Встречный довод для проверки", "status": "researching"},
        )
        self.assertEqual(ev_add.status_code, 200)
        self.assertIn("Встречный довод для проверки", ev_add.json()["evidence_against"])


if __name__ == "__main__":
    unittest.main()
