"""Stage 01 acceptance tests: registry, contracts, event bus, migrations, security."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.contracts import DomainHandler, EventEnvelope, HandlerResult
from app.db import connect, init_db
from app.event_bus import EventBus, list_domain_events
from app.migrations import apply_migrations, list_applied_migrations, rollback_to
from app.registry import MODULE_REGISTRY, build_architecture_map
from app.server import create_app


class _FlakyOnceHandler(DomainHandler):
    handler_id = "test.flaky_once"
    mode = "mock"
    subscribed_types = ("TEST_RETRY",)

    def __init__(self) -> None:
        self.calls = 0

    def handle(self, event: EventEnvelope) -> HandlerResult:
        self.calls += 1
        if self.calls == 1:
            return HandlerResult(ok=False, handler_id=self.handler_id, mode=self.mode, error="transient_error")
        return HandlerResult(ok=True, handler_id=self.handler_id, mode=self.mode, output={"recovered": True})


class Stage01ArchitectureTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "stage01_test.sqlite3"
        init_db(self.db_path, force_reset=True)
        self.app = create_app(self.db_path)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_stage01_registry_completeness(self) -> None:
        ids = {m.id for m in MODULE_REGISTRY}
        expected_w = {f"W{i:02d}" for i in range(1, 27)}
        expected_c = {f"C{i:02d}" for i in range(1, 21)}
        expected_g = {"G01", "G02", "G03", "G04"}
        expected_x = {"X01", "X02", "X03", "X04"}
        expected_t = {"T01", "T02"}

        self.assertTrue(expected_w.issubset(ids))
        self.assertTrue(expected_c.issubset(ids))
        self.assertTrue(expected_g.issubset(ids))
        self.assertTrue(expected_x.issubset(ids))
        self.assertTrue(expected_t.issubset(ids))
        self.assertEqual(len(MODULE_REGISTRY), 56)

        arch = build_architecture_map()
        self.assertEqual(arch["total_modules"], 56)
        self.assertGreater(len(arch["edges"]), 20)
        for edge in arch["edges"]:
            self.assertIn(edge["from"], ids)
            self.assertIn(edge["to"], ids)

        r = self.client.get("/api/v1/architecture/registry?status=implemented")
        self.assertEqual(r.status_code, 200)
        self.assertGreater(r.json()["total"], 0)

        m = self.client.get("/api/v1/architecture/map")
        self.assertEqual(m.status_code, 200)
        self.assertEqual(m.json()["counts"]["workplace_w"], 26)
        self.assertEqual(m.json()["counts"]["collector_c"], 20)

    def test_event_chain_persistence_and_idempotent_replay(self) -> None:
        idem_key = "stage01-chain-event-001"
        payload = {
            "type": "CONFLICT_DETECTED",
            "producer": "W01",
            "actor_id": "author-demo",
            "object_type": "case",
            "object_id": "DEMO-101",
            "correlation_id": "corr-stage01-test",
            "idempotency_key": idem_key,
            "payload": {"shift_id": "SHIFT-101"},
            "demo_flag": True,
        }
        first = self.client.post("/api/v1/domain-events/publish", json=payload)
        self.assertEqual(first.status_code, 200)
        self.assertTrue(first.json()["stored"])
        self.assertFalse(first.json()["duplicate"])
        ev_id = first.json()["event_id"]

        # Second publish with the same idempotency_key must NOT duplicate
        second = self.client.post("/api/v1/domain-events/publish", json=payload)
        self.assertEqual(second.status_code, 200)
        self.assertFalse(second.json()["stored"])
        self.assertTrue(second.json()["duplicate"])
        self.assertEqual(second.json()["event_id"], ev_id)

        chain = self.client.get("/api/v1/domain-events?correlation_id=corr-stage01-test")
        self.assertEqual(chain.status_code, 200)
        self.assertEqual(chain.json()["count"], 1)

    def test_event_bus_error_and_retry(self) -> None:
        bus = EventBus()
        handler = _FlakyOnceHandler()
        bus.register(handler)

        conn = connect(self.db_path)
        try:
            ev = EventEnvelope(
                type="TEST_RETRY",
                producer="C05",
                object_type="position",
                object_id="POS-001",
                idempotency_key="retry-key-1",
            )
            r1 = bus.publish(conn, ev)
            conn.commit()
            self.assertEqual(r1.failed_handlers, ["test.flaky_once"])

            # Retry failed handler
            r2_list = bus.retry_failed(conn, ev.event_id)
            conn.commit()
            self.assertEqual(len(r2_list), 1)
            self.assertTrue(r2_list[0].ok)
            self.assertEqual(r2_list[0].output["recovered"], True)

            row = conn.execute(
                "SELECT status, attempts FROM event_dispatch_log WHERE event_id = ? AND handler_id = ?",
                (ev.event_id, "test.flaky_once"),
            ).fetchone()
            self.assertEqual(row["status"], "succeeded")
            self.assertEqual(row["attempts"], 2)
        finally:
            conn.close()

    def test_walkthrough_populates_domain_event_journal(self) -> None:
        s1 = self.client.post("/api/v1/walkthrough/start", json={"scenario_id": "DEMO-101"})
        self.assertEqual(s1.status_code, 200)
        self.assertIn("event_id", s1.json()["event"])

        s2 = self.client.post("/api/v1/walkthrough/step", json={"scenario_id": "DEMO-101", "step": 2})
        self.assertEqual(s2.status_code, 200)

        conn = connect(self.db_path)
        try:
            events = list_domain_events(conn, limit=10)
            ev_types = {e["type"] for e in events}
            self.assertIn("CONFLICT_DETECTED", ev_types)
            self.assertIn("BITEMPORAL_CHECKED", ev_types)
        finally:
            conn.close()

    def test_reversible_migrations_wal_and_fk(self) -> None:
        conn = connect(self.db_path)
        try:
            self.assertEqual(conn.execute("PRAGMA journal_mode").fetchone()[0], "wal")
            self.assertEqual(conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)

            versions = [m["version"] for m in list_applied_migrations(conn)]
            self.assertTrue({"001", "002"}.issubset(set(versions)))

            rolled = rollback_to(conn, "001")
            self.assertIn("002", rolled)
            self.assertEqual([m["version"] for m in list_applied_migrations(conn)], ["001"])

            reapplied = apply_migrations(conn)
            self.assertIn("002", reapplied)
            self.assertTrue({"001", "002"}.issubset(set(m["version"] for m in list_applied_migrations(conn))))
        finally:
            conn.close()

    def test_stage01_security_boundaries(self) -> None:
        sec = self.client.get("/api/v1/architecture/security")
        self.assertEqual(sec.status_code, 200)
        data = sec.json()
        self.assertEqual(data["data_mode"], "synthetic_demo_only")
        self.assertFalse(data["client_archives_connected"])
        self.assertFalse(data["collector_write_to_workplace"])

        mig = self.client.get("/api/v1/architecture/migrations")
        self.assertEqual(mig.status_code, 200)
        self.assertEqual(mig.json()["journal_mode"], "wal")
        self.assertTrue(mig.json()["foreign_keys"])


if __name__ == "__main__":
    unittest.main()
