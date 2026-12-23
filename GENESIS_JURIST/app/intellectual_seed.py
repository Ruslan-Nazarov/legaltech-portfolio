"""Idempotent synthetic seed data for Stage 03 intellectual workspace."""

from __future__ import annotations

import json
import sqlite3

from .contracts import utc_now_iso


def seed_intellectual_data(conn: sqlite3.Connection) -> None:
    now = utc_now_iso()
    conn.execute(
        "INSERT OR REPLACE INTO demo_synthetic_meta (key, value, updated_at) VALUES ('architecture_stage', 'STAGE-03', ?)",
        (now,),
    )

    if conn.execute("SELECT COUNT(*) FROM instruction_item").fetchone()[0] == 0:
        conn.execute(
            """
            INSERT INTO instruction_item (item_id, item_kind, title, purpose, provenance, approved_version_no, collector_allowed, created_at, updated_at)
            VALUES
                ('SKL-01', 'skill', 'Анализ договора управления МКД', 'Проверка применимости ст. 162 ЖК РФ и добросовестности вместо формальной ст. 426 ГК РФ', 'author', 1, 1, ?, ?),
                ('PRM-01', 'prompt', 'Диагностический промпт до ответа', 'Задавать вопросы о стороне спора, акте осмотра и самовольной замене до вывода', 'snapshot', 1, 1, ?, ?)
            """,
            (now, now, now, now),
        )
        conn.execute(
            """
            INSERT INTO instruction_version (item_id, version_no, status, structure_note, body_text, provenance, author, diff_text, created_at)
            VALUES
                ('SKL-01', 1, 'approved', 'Базовая структура: условие → норма → оговорка', '1. Проверить наличие решения ОСС (ст. 162 ЖК РФ).\n2. Не применять автоматически ст. 426 ГК РФ.', 'author', 'Эксперт №1', 'Первый релиз', ?),
                ('PRM-01', 1, 'approved', 'Диагностический блок', 'Перед формулированием вывода уточни: (1) чей интерес защищается, (2) есть ли акт осмотра, (3) была ли самовольная замена.', 'snapshot', 'Собиратель (слепок)', 'Первый релиз', ?)
            """,
            (now, now),
        )

    if conn.execute("SELECT COUNT(*) FROM polyphony_session").fetchone()[0] == 0:
        roles = [
            {"id": "ROLE-AUTHOR", "role": "Автор-юрист", "is_ai": False, "instruction": "Ведёт дискуссию и принимает решения", "voice_profile": "human"},
            {"id": "ROLE-THEORIST", "role": "Теоретик права", "is_ai": True, "instruction": "Анализирует системные принципы и битемпоральность", "voice_profile": "calm_baritone_mock"},
            {"id": "ROLE-CRITIC", "role": "Оппонент / Критик", "is_ai": True, "instruction": "Ищет слабые места и контрпримеры", "voice_profile": "sharp_alto_mock"},
            {"id": "ROLE-COLLECTOR", "role": "Собиратель", "is_ai": True, "instruction": "Фиксирует сдвиги и пробелы как наблюдатель или участник", "voice_profile": "neutral_synth_mock"},
        ]
        conn.execute(
            """
            INSERT INTO polyphony_session (session_id, topic, collector_mode, status, roles_json, saved_arguments_json, created_at, updated_at)
            VALUES ('POLY-01', 'Публичность договора управления МКД: границы ст. 162 ЖК РФ', 'participant', 'active', ?, '[]', ?, ?)
            """,
            (json.dumps(roles, ensure_ascii=False), now, now),
        )
        conn.execute(
            """
            INSERT INTO polyphony_turn (session_id, turn_order, speaker_id, speaker_role, is_ai, addressed_to, modality, voice_profile, content, created_at)
            VALUES ('POLY-01', 1, 'ROLE-AUTHOR', 'Автор-юрист', 0, 'all', 'text', 'human',
                    'Коллеги, оценим устойчивость позиции о непубличном характере договора управления МКД.', ?)
            """,
            (now,),
        )
