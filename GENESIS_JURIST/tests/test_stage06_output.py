"""Stage 06 acceptance tests: Output Gateway & External Platform (G03, X01-X04)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.mcp_server import call_mcp_tool
from app.migrations import apply_migrations, list_applied_migrations, rollback_to
from app.server import create_app


class Stage06OutputGatewayTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "stage06.sqlite3"
        init_db(self.db_path, force_reset=True)
        self.client = TestClient(create_app(self.db_path))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_seeded_packages_have_required_fields_and_draft_blocked_from_compile(self) -> None:
        ov = self.client.get("/api/v1/output/overview").json()
        self.assertEqual(ov["published_packages"], 2)
        self.assertEqual(ov["draft_packages"], 1)
        self.assertFalse(ov["isolation_rules"]["drafts_exposed_externally"])

        pkgs = self.client.get("/api/v1/output/packages").json()["packages"]
        by_id = {p["package_id"]: p for p in pkgs}
        p11 = by_id["PKG-ZHKH-1.1"]
        for field in (
            "package_id", "author_label", "version", "domain_scope",
            "selected_position_ids", "selected_principle_ids", "selected_method_ids",
            "conditions", "limitations", "status", "provenance", "permissions", "checksum",
        ):
            self.assertIn(field, p11)
        self.assertEqual(p11["status"], "published")
        self.assertTrue(len(p11["checksum"]) >= 16)

        # Draft contains unconfirmed PO-HYP-001 -> compile MUST fail
        res = self.client.post("/api/v1/output/packages/PKG-ZHKH-DRAFT-01/compile")
        self.assertEqual(res.status_code, 400)
        self.assertIn("PO-HYP-001", res.json()["detail"])

    def test_full_lifecycle_events_and_collector_cannot_approve(self) -> None:
        # Privacy check blocks PII in package title/conditions
        pii_pkg = self.client.post("/api/v1/output/packages", json={
            "title": "Пакет с ИНН 7700987654 и ООО «ДомСервис-Синтез»",
            "selected_position_ids": ["PO-POS-MKD"],
            "conditions": ["Применять при проверке ОСС"],
            "limitations": ["Без ПДн"],
        }).json()["package"]
        pii_comp = self.client.post(f"/api/v1/output/packages/{pii_pkg['package_id']}/compile")
        self.assertEqual(pii_comp.status_code, 400)

        # Clean confirmed package
        clean = self.client.post("/api/v1/output/packages", json={
            "title": "Чистый пакет ЖКХ v1.3",
            "version": "v1.3",
            "product_kind": "skill",
            "selected_position_ids": ["PO-POS-MKD"],
            "selected_principle_ids": ["PO-PRIN-GOODFAITH"],
            "selected_method_ids": ["PO-OPER-OSS"],
            "conditions": ["Только для споров по МКД в РФ."],
            "limitations": ["Не является индивидуальной консультацией."],
        })
        self.assertEqual(clean.status_code, 200)
        pid = clean.json()["package"]["package_id"]

        # Publish before compile/approve -> blocked
        self.assertEqual(
            self.client.post(f"/api/v1/output/packages/{pid}/publish", json={"published_by": "author"}).status_code,
            400,
        )

        # Compile -> emits package.compiled
        comp = self.client.post(f"/api/v1/output/packages/{pid}/compile")
        self.assertEqual(comp.status_code, 200)
        self.assertEqual(comp.json()["package"]["status"], "compiled")
        self.assertEqual(comp.json()["event"]["type"], "package.compiled")

        # Collector direct approval -> blocked 403
        bad_appr = self.client.post(f"/api/v1/output/packages/{pid}/approve", json={"author_id": "collector"})
        self.assertEqual(bad_appr.status_code, 403)

        # Author approves -> ok
        appr = self.client.post(f"/api/v1/output/packages/{pid}/approve", json={"author_id": "expert-civil-zhkh"})
        self.assertEqual(appr.status_code, 200)
        self.assertEqual(appr.json()["package"]["status"], "approved")

        # Publish -> emits package.published
        pub = self.client.post(f"/api/v1/output/packages/{pid}/publish", json={"published_by": "expert-civil-zhkh"})
        self.assertEqual(pub.status_code, 200)
        self.assertEqual(pub.json()["package"]["status"], "published")
        self.assertEqual(pub.json()["event"]["type"], "package.published")

    def test_diff_between_two_releases(self) -> None:
        r = self.client.get("/api/v1/output/packages/diff?from_id=PKG-ZHKH-1.0&to_id=PKG-ZHKH-1.1")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("PO-POS-RAD", data["added_positions"])
        self.assertIn("PO-PRIN-GOODFAITH", data["added_principles"])
        self.assertIn("PO-METH-SEAM", data["added_methods"])
        self.assertIn("+", data["unified_diff"])

    def test_external_query_journal_and_draft_isolation(self) -> None:
        # Draft access -> 403 and logged
        blocked = self.client.post("/api/v1/output/external/query", json={
            "package_id": "PKG-ZHKH-DRAFT-01",
            "query": "Проверка доступа к черновику",
        })
        self.assertEqual(blocked.status_code, 403)

        # Published external listing excludes drafts
        ext_list = self.client.get("/api/v1/output/external/packages").json()["packages"]
        ext_ids = {p["package_id"] for p in ext_list}
        self.assertIn("PKG-ZHKH-1.1", ext_ids)
        self.assertNotIn("PKG-ZHKH-DRAFT-01", ext_ids)

        # Valid external query -> synthetic comparison + event external.request_completed
        ok = self.client.post("/api/v1/output/external/query", json={
            "package_id": "PKG-ZHKH-1.1",
            "query": "Является ли договор управления МКД публичным договором по ст. 426 ГК РФ?",
        })
        self.assertEqual(ok.status_code, 200)
        d = ok.json()
        self.assertTrue(d["is_synthetic_comparison"])
        self.assertEqual(d["event"]["type"], "external.request_completed")
        self.assertTrue(d["base_answer"])
        self.assertTrue(d["refined_answer"])
        self.assertTrue(len(d["used_elements"]) > 0)

        # Verify journal records both 403 and 200
        logs = self.client.get("/api/v1/output/external/logs").json()["logs"]
        statuses = {l["http_status"] for l in logs}
        self.assertIn(403, statuses)
        self.assertIn(200, statuses)

        # Feedback routed through G01 with PII redaction
        fb = self.client.post("/api/v1/output/external/feedback", json={
            "request_id": d["request_id"],
            "package_id": "PKG-ZHKH-1.1",
            "package_version": "v1.1",
            "text": "Добавьте условие про ОСС; контакт +7-900-123-45-67 ИНН 7700987654",
        })
        self.assertEqual(fb.status_code, 200)
        fb_item = fb.json()["feedback"]
        self.assertEqual(fb_item["routed_to_gateway"], "G01_READONLY_IN")
        self.assertEqual(fb_item["pii_redacted"], 1)
        self.assertNotIn("7700987654", fb_item["sanitized_text"])

    def test_mcp_read_only_tools_and_refusals(self) -> None:
        self.assertEqual(call_mcp_tool("ping", db_path=self.db_path)["status"], "ok")
        pkgs = call_mcp_tool("list_published_packages", db_path=self.db_path)["packages"]
        self.assertTrue(all(p["status"] == "published" for p in pkgs))
        self.assertNotIn("PKG-ZHKH-DRAFT-01", {p["package_id"] for p in pkgs})

        prins = call_mcp_tool("fetch_published_principles", {"package_id": "PKG-ZHKH-1.1"}, db_path=self.db_path)
        self.assertTrue(len(prins["items"]) >= 2)
        meths = call_mcp_tool("fetch_published_methods", {"package_id": "PKG-ZHKH-1.1"}, db_path=self.db_path)
        self.assertTrue(len(meths["items"]) >= 2)
        vers = call_mcp_tool("list_package_versions", db_path=self.db_path)["versions"]
        self.assertEqual(len(vers), 2)

        # Refusals for draft, archive, interview
        draft_ref = call_mcp_tool("fetch_published_principles", {"package_id": "PKG-ZHKH-DRAFT-01"}, db_path=self.db_path)
        self.assertIn("access_denied", draft_ref["error"])
        arch_ref = call_mcp_tool("fetch_archive", {}, db_path=self.db_path)
        self.assertIn("access_denied", arch_ref["error"])
        int_ref = call_mcp_tool("fetch_interview", {}, db_path=self.db_path)
        self.assertIn("access_denied", int_ref["error"])

    def test_migration_007_reversible(self) -> None:
        conn = connect(self.db_path)
        try:
            rolled = rollback_to(conn, "006")
            self.assertIn("007", rolled)
            self.assertNotIn("007", [m["version"] for m in list_applied_migrations(conn)])
            applied = apply_migrations(conn)
            self.assertIn("007", applied)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
