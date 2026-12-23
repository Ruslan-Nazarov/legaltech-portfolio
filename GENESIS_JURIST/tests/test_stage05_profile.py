"""Stage 05 acceptance tests: Professional Profile, History & 5 Graphs (C16-C20)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.migrations import apply_migrations, list_applied_migrations, rollback_to
from app.server import create_app


class Stage05ProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_stage05.sqlite3"
        init_db(self.db_path)
        self.app = create_app(db_path=self.db_path)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_primary_capture_and_no_fake_completeness(self) -> None:
        ov = self.client.get("/api/v1/profile/overview")
        self.assertEqual(ov.status_code, 200)
        data = ov.json()
        self.assertTrue(data["single_continuous_model"])
        self.assertIsNone(data["absolute_completeness_pct"])

        tasks = self.client.get("/api/v1/profile/init-tasks").json()
        self.assertEqual(tasks["count"], 12)
        self.assertTrue(all(t["blocks_lawyer_work"] == 0 for t in tasks["tasks"]))

        cov = self.client.get("/api/v1/profile/source-coverage").json()
        self.assertIsNone(cov["absolute_completeness_pct"])
        self.assertGreaterEqual(len(cov["coverage"]), 5)

    def test_gradual_mkd_shift_and_separated_fields(self) -> None:
        detail = self.client.get("/api/v1/profile/objects/PO-POS-MKD")
        self.assertEqual(detail.status_code, 200)
        body = detail.json()
        obj = body["object"]
        versions = body["versions"]

        self.assertEqual(obj["current_version"], 3)
        self.assertEqual(len(versions), 3)
        self.assertEqual([v["version_no"] for v in versions], [3, 2, 1])
        self.assertEqual(versions[0]["actuality_status"], "current")
        self.assertEqual(versions[1]["actuality_status"], "superseded")
        self.assertEqual(versions[2]["actuality_status"], "superseded")
        self.assertGreaterEqual(len(obj["alt_causes"]), 3)
        self.assertTrue(obj["ai_comparison"]["substantive_shift"])
        # Distinct origin, confirmation, and actuality fields
        self.assertIn("origin_kind", obj)
        self.assertIn("confirmation_status", obj)
        self.assertIn("actuality_status", obj)

    def test_no_auto_confirm_and_deduplication(self) -> None:
        payload = {
            "canonical_key": "hyp:test:unique_check",
            "object_kind": "knowledge",
            "title": "Тестовая гипотеза ИИ",
            "summary": "Предложение без подтверждения автора.",
            "origin_kind": "hypothesis",
        }
        r1 = self.client.post("/api/v1/profile/objects", json=payload)
        self.assertEqual(r1.status_code, 200)
        b1 = r1.json()
        self.assertFalse(b1["duplicate"])
        self.assertFalse(b1["auto_confirmed"])
        self.assertEqual(b1["object"]["confirmation_status"], "unconfirmed")

        # Second call with same canonical_key must deduplicate
        r2 = self.client.post("/api/v1/profile/objects", json=payload)
        self.assertEqual(r2.status_code, 200)
        self.assertTrue(r2.json()["duplicate"])

    def test_confirm_reject_and_snapshot_events(self) -> None:
        # Confirm hypothesis -> new version, old preserved, events emitted
        conf = self.client.post(
            "/api/v1/profile/objects/PO-HYP-001/confirm",
            json={"change_reason": "Автор проверил и подтвердил", "cause_kind": "practice_change"},
        )
        self.assertEqual(conf.status_code, 200)
        cb = conf.json()
        self.assertEqual(cb["object"]["current_version"], 2)
        self.assertEqual(cb["object"]["confirmation_status"], "confirmed")
        self.assertEqual(len(cb["versions"]), 2)
        self.assertEqual(cb["versions"][1]["actuality_status"], "superseded")
        self.assertIn("knowledge.confirmed", cb["events_emitted"])
        self.assertIn("profile.updated", cb["events_emitted"])

        # Create another hypothesis and reject it
        created = self.client.post(
            "/api/v1/profile/objects",
            json={
                "canonical_key": "hyp:test:to_reject",
                "object_kind": "knowledge",
                "title": "Гипотеза к отклонению",
                "summary": "Неподтверждённое предложение ИИ.",
                "origin_kind": "ai_proposal",
            },
        ).json()
        oid = created["object"]["object_id"]
        rej = self.client.post(f"/api/v1/profile/objects/{oid}/reject", json={"reason": "Ошибочная аналогия"})
        self.assertEqual(rej.status_code, 200)
        self.assertEqual(rej.json()["object"]["confirmation_status"], "rejected")
        self.assertIn("knowledge.rejected", rej.json()["events_emitted"])

        # Release snapshot
        rel = self.client.post(
            "/api/v1/profile/snapshots/release",
            json={"title": "Тестовый снимок", "changelog": "Проверка profile.released"},
        )
        self.assertEqual(rel.status_code, 200)
        self.assertIn("profile.released", rel.json()["events_emitted"])
        self.assertIsNone(rel.json()["snapshot"]["absolute_completeness_pct"])

        # Verify events landed in durable domain_event bus
        ev_types = {e["type"] for e in self.client.get("/api/v1/domain-events?limit=100").json()["events"]}
        for expected in ("knowledge.confirmed", "knowledge.rejected", "profile.updated", "profile.released"):
            self.assertIn(expected, ev_types)

    def test_five_graphs_and_clickable_provenance(self) -> None:
        gs = self.client.get("/api/v1/profile/graphs").json()
        self.assertTrue(gs["separate_from_w10_legal_graphs"])
        kinds = [g["graph_kind"] for g in gs["graphs"]]
        self.assertEqual(kinds, ["sources", "positions", "principles", "methods_operations", "history"])

        hist = self.client.get("/api/v1/profile/graphs/history").json()
        self.assertGreaterEqual(len(hist["nodes"]), 3)
        self.assertGreaterEqual(len(hist["edges"]), 2)

        prov = self.client.get("/api/v1/profile/graphs/history/node/GN-HIS-3/provenance").json()
        self.assertEqual(prov["referenced_object"]["object_id"], "PO-POS-MKD")
        self.assertEqual(len(prov["versions"]), 3)

    def test_ai_compare_style_only_vs_substantive(self) -> None:
        style = self.client.post(
            "/api/v1/profile/ai-compare",
            json={
                "before_ai": "Договор управления МКД является публичным договором.",
                "author_edit": "Договор управления МКД, как правило, является публичным договором!",
            },
        ).json()
        self.assertTrue(style["style_only_change"])
        self.assertFalse(style["substantive_shift"])

        sub = self.client.post(
            "/api/v1/profile/ai-compare",
            json={
                "before_ai": "Договор управления МКД является публичным договором.",
                "author_edit": "Договор управления МКД не является публичным договором; утверждает ОСС.",
            },
        ).json()
        self.assertFalse(sub["style_only_change"])
        self.assertTrue(sub["substantive_shift"])

    def test_contracts_c16_c20_completed_and_migration_006_reversible(self) -> None:
        c = self.client.get("/api/v1/collector/contracts/c16-c20").json()
        self.assertEqual(c["stage"], "05")
        self.assertTrue(all(item["status"] == "implemented" for item in c["contracts"]))

        conn = connect(self.db_path)
        try:
            rolled = rollback_to(conn, "005")
            self.assertIn("006", rolled)
            vers = [m["version"] for m in list_applied_migrations(conn)]
            self.assertNotIn("006", vers)
            applied = apply_migrations(conn)
            self.assertIn("006", applied)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
