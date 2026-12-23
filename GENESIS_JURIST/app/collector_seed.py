"""Idempotent synthetic seed data for Stage 04 Collector & Gateway (C01-C15, C18)."""

from __future__ import annotations

import hashlib
import json
import sqlite3

from .db import utc_now


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


def seed_collector_data(conn: sqlite3.Connection) -> None:
    """Seed initial Read-Only sources, settings, and floating chat welcome message."""
    now = utc_now()

    for prof_id in ("expert-civil-zhkh", "expert-procurement-44fz"):
        conn.execute(
            """
            INSERT OR IGNORE INTO collector_settings (profile_id, paused, intervention_level, auto_open, updated_at)
            VALUES (?, 0, 'queue', 0, ?)
            """,
            (prof_id, now),
        )

    existing_sources = conn.execute("SELECT COUNT(*) AS c FROM collector_source").fetchone()["c"]
    if existing_sources > 0:
        return

    seed_sources = [
        {
            "source_id": "SRC-SEED-001",
            "type": "consultation_edit",
            "origin_module": "W01",
            "author_id": "expert-civil-zhkh",
            "content_ref": "workplace_case:DEMO-101",
            "raw_preview": (
                "Договор управления МКД НЕ является публичным договором (ст. 426 ГК РФ): "
                "условия утверждает ОСС (ст. 162 ЖК РФ) с учётом свободы договора (ст. 9 ГК РФ)."
            ),
            "provenance": "seed:workplace_case:DEMO-101",
            "status": "processed",
        },
        {
            "source_id": "SRC-SEED-002",
            "type": "npa",
            "origin_module": "W08",
            "author_id": "system-monitor",
            "content_ref": "npa:PP-491-p6",
            "raw_preview": "ПП РФ № 491, п. 6: внутридомовая система отопления включает стояки и обогревающие элементы до первого отключающего устройства.",
            "provenance": "seed:monitoring:PP-491",
            "status": "discovered",
        },
        {
            "source_id": "SRC-SEED-003",
            "type": "instruction",
            "origin_module": "W16",
            "author_id": "expert-civil-zhkh",
            "content_ref": "instruction_item:SKL-01@v1",
            "raw_preview": "Скилл SKL-01: проверка применимости позиций по ЖКХ и МКД перед формулировкой ответа.",
            "provenance": "seed:intellectual:SKL-01",
            "status": "discovered",
        },
        {
            "source_id": "SRC-SEED-004",
            "type": "news",
            "origin_module": "W06",
            "author_id": "news-feed-mock",
            "content_ref": "news:DEMO-N01",
            "raw_preview": "Обзор практики по перерасчёту КР на СОИ без решения ОСС (ПП РФ № 92).",
            "provenance": "seed:information:news",
            "status": "discovered",
        },
        {
            "source_id": "SRC-SEED-005",
            "type": "feedback",
            "origin_module": "W23",
            "author_id": "lawyer_to_ai",
            "content_ref": "feedback_entry:FB-SEED-01",
            "raw_preview": "Уточнить исключение для случаев самовольной замены радиатора без проекта.",
            "provenance": "seed:communication:feedback",
            "status": "discovered",
        },
    ]

    for s in seed_sources:
        conn.execute(
            """
            INSERT OR IGNORE INTO collector_source (
                source_id, type, origin_module, author_id, created_at, observed_at,
                version, content_ref, content_hash, permissions, sensitivity,
                provenance, demo_flag, enabled, raw_preview, status
            ) VALUES (?, ?, ?, ?, ?, ?, '1', ?, ?, 'readonly', 'synthetic_demo', ?, 1, 1, ?, ?)
            """,
            (
                s["source_id"],
                s["type"],
                s["origin_module"],
                s["author_id"],
                now,
                now,
                s["content_ref"],
                _sha(s["raw_preview"]),
                s["provenance"],
                s["raw_preview"],
                s["status"],
            ),
        )

    # Seed one initial observation -> knowledge -> event -> research -> hypothesis -> question chain for DEMO-101
    conn.execute(
        """
        INSERT OR IGNORE INTO collector_observation (
            observation_id, source_id, normalized_text, classification, group_key,
            significance, queue_status, created_at, updated_at
        ) VALUES (
            'OBS-SEED-001', 'SRC-SEED-001',
            'договор управления мкд не является публичным договором ст. 426 гк рф условия утверждает осс ст. 162 жк рф',
            'norm_shift_candidate', 'mkd_contract_nature', 0.92, 'processed', ?, ?
        )
        """,
        (now, now),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO collector_knowledge (
            knowledge_id, observation_id, source_id, unit_kind, title, content,
            conditions_json, matched_position_ids_json, match_context, confirmation_status, created_at
        ) VALUES (
            'KNW-SEED-001', 'OBS-SEED-001', 'SRC-SEED-001', 'position',
            'Непубличный характер договора управления МКД',
            'Условия договора управления утверждаются решением ОСС (ст. 162 ЖК РФ), поэтому прежняя аналогия с публичным договором (ст. 426 ГК РФ) пересматривается.',
            ?, ?, 'Контекст: ЖКХ РФ; сопоставлено с POS-002 (требуется пересмотр)', 'unconfirmed', ?
        )
        """,
        (
            json.dumps(["наличие действующего решения ОСС", "добросовестность УО"], ensure_ascii=False),
            json.dumps(["POS-002"], ensure_ascii=False),
            now,
        ),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO collector_event (
            event_id, event_kind, source_id, knowledge_id, shift_id, profile_id,
            summary, significance, status, valid_time, recorded_time, created_at
        ) VALUES (
            'PEV-SEED-001', 'shift', 'SRC-SEED-001', 'KNW-SEED-001', 'SHIFT-101',
            'expert-civil-zhkh',
            'Сдвиг квалификации договора управления МКД: публичный → непубличный (связан с SHIFT-101)',
            0.92, 'detected', '2026-06-15', '2026-05-02', ?
        )
        """,
        (now,),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO collector_research (
            research_id, event_id, profile_id, title, sources_json, facts_json, norms_json,
            practice_json, interim_positions_json, alt_causes_json, evidence_json,
            primary_cause, status, prototype_mode, created_at, updated_at
        ) VALUES (
            'RES-SEED-001', 'PEV-SEED-001', 'expert-civil-zhkh',
            'Проверка оснований сдвига квалификации договора управления МКД',
            ?, ?, ?, ?, ?, ?, ?,
            'practice_change', 'researching', 'methodology_mock', ?, ?
        )
        """,
        (
            json.dumps(["SRC-SEED-001", "workplace_case:DEMO-101"], ensure_ascii=False),
            json.dumps(["УО отказалась от старой типовой оферты без решения ОСС"], ensure_ascii=False),
            json.dumps(["ст. 162 ЖК РФ", "ст. 426 ГК РФ", "ст. 9 ГК РФ"], ensure_ascii=False),
            json.dumps(["Методологический mock: сравнение с позицией ВС РФ и типовой практикой"], ensure_ascii=False),
            json.dumps(["POS-002 (действует, но требует пересмотра)"], ensure_ascii=False),
            json.dumps(["practice_change", "principle_change", "law_change", "error"], ensure_ascii=False),
            json.dumps([{"kind": "for", "text": "ст. 162 ЖК РФ требует утверждения условий ОСС"}], ensure_ascii=False),
            now,
            now,
        ),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO collector_hypothesis (
            hypothesis_id, research_id, event_id, statement, cause_kind,
            evidence_for_json, evidence_against_json, alternatives_json, history_json,
            status, created_at, updated_at
        ) VALUES (
            'HYP-SEED-001', 'RES-SEED-001', 'PEV-SEED-001',
            'Сдвиг обусловлен изменением подхода к соотношению ст. 162 ЖК РФ и ст. 426 ГК РФ (практика и принцип свободы договора).',
            'practice_change', ?, ?, ?, ?, 'researching', ?, ?
        )
        """,
        (
            json.dumps(["Правка юриста в DEMO-101 прямо ссылается на ст. 162 ЖК РФ и ст. 9 ГК РФ"], ensure_ascii=False),
            json.dumps(["В базовой позиции POS-002 сохраняется историческая оговорка о ст. 426 ГК РФ"], ensure_ascii=False),
            json.dumps(["law_change", "error", "gradual_migration"], ensure_ascii=False),
            json.dumps([{"at": now, "status": "proposed", "note": "Создана при старте исследования"}], ensure_ascii=False),
            now,
            now,
        ),
    )
    conn.execute(
        """
        INSERT OR IGNORE INTO collector_question (
            question_id, profile_id, event_id, research_id, hypothesis_id,
            question_text, basis, sources_json, priority, status, created_at
        ) VALUES (
            'QUE-SEED-001', 'expert-civil-zhkh', 'PEV-SEED-001', 'RES-SEED-001', 'HYP-SEED-001',
            'Имеется ли исключение, когда старая оферта продолжает действовать до утверждения нового решения ОСС?',
            'Обнаружено расхождение с POS-002; ответ не найден в доступных источниках.',
            ?, 'high', 'open', ?
        )
        """,
        (json.dumps(["SRC-SEED-001", "POS-002"], ensure_ascii=False), now),
    )

    conn.execute(
        """
        INSERT OR IGNORE INTO collector_chat_message (
            message_id, profile_id, sender, content, modality, intervention_level,
            research_id, event_id, question_id, initiated_by, created_at
        ) VALUES (
            'MSG-SEED-001', 'expert-civil-zhkh', 'collector',
            'Зафиксирован кандидат на сдвиг по DEMO-101 (непубличность договора управления МКД). Создано исследование RES-SEED-001 и 1 открытый вопрос. Знание остаётся unconfirmed до вашего решения.',
            'text', 'queue', 'RES-SEED-001', 'PEV-SEED-001', 'QUE-SEED-001', 'collector', ?
        )
        """,
        (now,),
    )
