"""Stage 03 acceptance tests: W14 deepened, W16–W23, events, and migration 004."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.event_bus import list_domain_events
from app.migrations import apply_migrations, list_applied_migrations, rollback_to
from app.server import create_app


class Stage03IntellectualTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "stage03_test.sqlite3"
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

    def test_skill_revision_ab_test_and_feedback(self) -> None:
        sv = self.client.post(
            "/api/v1/instructions/items/SKL-01/versions",
            json={
                "body_text": "1. Проверить решение ОСС.\n2. Применить ст. 9 ГК РФ и принцип добросовестности.",
                "structure_note": "Добавлен принцип добросовестности",
                "provenance": "author",
                "approve": True,
            },
        )
        self.assertEqual(sv.status_code, 200)
        self.assertEqual(sv.json()["version_no"], 2)
        self.assertIn("+", sv.json()["diff_text"])

        pv = self.client.post(
            "/api/v1/instructions/items/PRM-01/versions",
            json={"body_text": "Уточнить сторону спора, акт осмотра и самовольную замену.", "provenance": "ai", "approve": False},
        )
        self.assertEqual(pv.status_code, 200)
        self.assertEqual(pv.json()["version_no"], 2)

        exp = self.client.get("/api/v1/instructions/items/SKL-01/export")
        self.assertEqual(exp.status_code, 200)
        self.assertIn("version: v2", exp.json()["markdown"])

        # Two A/B tests (initial + retest)
        for score in ("v2_better", "v2_confirmed"):
            pg = self.client.post(
                "/api/v1/playground/ab",
                json={"item_id": "SKL-01", "question": "Публичен ли договор МКД?", "version_a": 1, "version_b": 2, "lawyer_score": score},
            )
            self.assertEqual(pg.status_code, 200)
            self.assertEqual(pg.json()["mode"], "mock")

        fb = self.client.post(
            "/api/v1/feedback/entries",
            json={"source_role": "lawyer_to_ai", "target_type": "skill", "target_id": "SKL-01", "comment": "Улучшение подтверждено", "reaction": "instruction_change"},
        )
        self.assertEqual(fb.status_code, 200)

        self.assertTrue({"skill.revised", "prompt.revised", "skill.tested", "feedback.recorded"}.issubset(self._event_types()))

    def test_article_with_revisions(self) -> None:
        r1 = self.client.post(
            "/api/v1/authoring/documents/MAT-01/revise",
            json={"body_text": "Редакция 3: добавлен анализ ст. 9 ГК РФ.", "change_kind": "substantive", "author": "Эксперт №1", "linked_sources": ["DEMO-101"]},
        )
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.json()["version_no"], 3)

        r2 = self.client.post(
            "/api/v1/authoring/documents/MAT-01/revise",
            json={"body_text": "Редакция 4: исправлена опечатка.", "change_kind": "technical", "author": "Редактор"},
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.json()["version_no"], 4)

        revs = self.client.get("/api/v1/authoring/documents/MAT-01/revisions")
        self.assertEqual(revs.status_code, 200)
        self.assertEqual(len(revs.json()["revisions"]), 2)
        self.assertIn("document.revised", self._event_types())

    def test_primary_interview_completion(self) -> None:
        iv = self.client.post(
            "/api/v1/communication/interviews",
            json={
                "interview_kind": "primary",
                "question_text": "Как фиксировать сдвиг метода?",
                "question_basis": "Первичное интервью автора",
                "author_answer": "Через Shift Object с разделением valid_time и recorded_time.",
                "sources": ["DEMO-101", "DEMO-103"],
                "confirmed": True,
            },
        )
        self.assertEqual(iv.status_code, 200)
        self.assertEqual(iv.json()["status"], "completed")
        self.assertIn("interview.completed", self._event_types())

    def test_polyphony_discussion_three_ai_roles(self) -> None:
        for sid, role, txt in [
            ("ROLE-THEORIST", "Теоретик права", "Важен принцип добросовестности (ст. 9 ГК РФ)."),
            ("ROLE-CRITIC", "Оппонент / Критик", "Проверим риск злоупотребления правом со стороны УО."),
            ("ROLE-COLLECTOR", "Собиратель", "Фиксирую сдвиг и связываю с POS-002."),
        ]:
            t = self.client.post(
                "/api/v1/communication/polyphony/POLY-01/turns",
                json={"speaker_id": sid, "speaker_role": role, "is_ai": True, "content": txt, "modality": "voice_mock"},
            )
            self.assertEqual(t.status_code, 200)
            self.assertTrue(t.json()["is_ai"])

        pause = self.client.post("/api/v1/communication/polyphony/POLY-01/status", json={"status": "paused"})
        self.assertEqual(pause.status_code, 200)

        done = self.client.post(
            "/api/v1/communication/polyphony/POLY-01/status",
            json={"status": "completed", "saved_arguments": ["Добросовестность", "Проверка злоупотребления"]},
        )
        self.assertEqual(done.status_code, 200)
        self.assertIn("discussion.completed", self._event_types())

    def test_survey_and_dialogs(self) -> None:
        srv = self.client.post(
            "/api/v1/communication/surveys",
            json={"specialization": "ЖКХ / ГК РФ", "history_note": "15 лет практики", "gaps": ["ПП РФ № 92"]},
        )
        self.assertEqual(srv.status_code, 200)
        self.assertFalse(srv.json()["replaces_archive"])

        msg = self.client.post(
            "/api/v1/communication/dialogs/TH-01/messages",
            json={"sender_role": "author", "content": "Проверим тезис", "modality": "voice_mock"},
        )
        self.assertEqual(msg.status_code, 200)
        self.assertFalse(msg.json()["is_ai"])

    def test_migration_004_reversible(self) -> None:
        conn = connect(self.db_path)
        try:
            vers = [m["version"] for m in list_applied_migrations(conn)]
            self.assertIn("004", vers)
            self.assertTrue(all(v in vers for v in ("001", "002", "003", "004")))
            rolled = rollback_to(conn, "003")
            self.assertIn("004", rolled)
            reapplied = apply_migrations(conn)
            self.assertIn("004", reapplied)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
