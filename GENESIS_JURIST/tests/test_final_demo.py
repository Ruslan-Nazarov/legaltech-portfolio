"""Final demo acceptance checks for «Генезис юриста»."""

from __future__ import annotations

import pathlib
import tempfile
import unittest

from fastapi.testclient import TestClient

from app.server import create_app

ROOT = pathlib.Path(__file__).resolve().parent.parent


class FinalDemoTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = pathlib.Path(self._tmp.name) / "final_demo.sqlite3"
        self.client = TestClient(create_app(db_path=self.db_path))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_main_home_branding_and_no_legacy_name_in_ui(self) -> None:
        html = (ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Генезис юриста", html)
        self.assertIn("Архитектура формирования, развития и воспроизводства профессионального мышления", html)
        self.assertIn("demoHome", html)
        self.assertIn("tourReturnBanner", html)
        self.assertNotIn("GigaLegal", html)
        self.assertNotIn("Демо v7", html)
        self.assertNotIn("Кабинет v2", html)

    def test_seven_directions_cover_all_d01_d12_scenarios(self) -> None:
        js = (ROOT / "app" / "static" / "demo_engine_v7.js").read_text(encoding="utf-8")
        self.assertNotIn("GigaLegal", js)
        expected_directions = [
            "Становление профессионального знания",
            "Как мыслит юрист",
            "Развитие правовых позиций",
            "Исследовательский диалог",
            "Формализация профессионального метода",
            "Взаимное развитие юриста и ИИ",
            "Передача профессионального опыта",
        ]
        for title in expected_directions:
            self.assertIn(title, js, f"Missing direction: {title}")
        for idx in range(1, 13):
            code = f"D{idx:02d}"
            self.assertIn(f"'{code}'", js, f"Scenario {code} not linked in directions")
        for fn in ("startBriefTour", "startFullTour", "startDirection", "suspendToWorkspace", "resumeFromWorkspace"):
            self.assertIn(fn, js)

    def test_collector_cabinet_eight_sections(self) -> None:
        js = (ROOT / "app" / "static" / "app.js").read_text(encoding="utf-8")
        for label in (
            "Исследуемые источники",
            "Элементы знания",
            "Исторические изменения",
            "Противоречия",
            "Конкурирующие гипотезы",
            "Вопросы юристу",
            "Подтверждённые результаты",
            "Предложения к инструкциям",
        ):
            self.assertIn(label, js, f"Missing collector section: {label}")
        self.assertNotIn("GigaLegal Demo 2026", js)

    def test_scenarios_russian_text_and_reset(self) -> None:
        resp = self.client.get("/api/v1/demo-engine/scenarios")
        self.assertEqual(resp.status_code, 200)
        scenarios = resp.json()["scenarios"]
        self.assertEqual(len(scenarios), 13)
        for sc in scenarios:
            self.assertNotIn("GigaLegal", sc["title"])
            self.assertNotIn("GigaLegal", sc["description"])
            self.assertNotIn("mock LLM", sc["description"])
            detail = self.client.get(f"/api/v1/demo-engine/scenarios/{sc['scenario_id']}").json()
            for st in detail["steps"]:
                self.assertNotIn("GigaLegal", st["explanation"])

        reset_resp = self.client.post("/api/v1/demo-engine/reset", json={})
        self.assertEqual(reset_resp.status_code, 200)
        self.assertEqual(reset_resp.json()["status"], "reset_ok")


if __name__ == "__main__":
    unittest.main()
