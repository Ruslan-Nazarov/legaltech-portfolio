"""Idempotent synthetic seed data for Stage 02 workplace modules."""

from __future__ import annotations

import hashlib
import json
import sqlite3

from .contracts import utc_now_iso


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.strip().lower().encode("utf-8")).hexdigest()[:24]


def seed_workplace_data(conn: sqlite3.Connection) -> None:
    """Populate Stage 02 synthetic tables idempotently (safe on existing DBs)."""
    now = utc_now_iso()

    # Update stage marker
    conn.execute(
        "INSERT OR REPLACE INTO demo_synthetic_meta (key, value, updated_at) VALUES ('architecture_stage', 'STAGE-02', ?)",
        (now,),
    )

    # W03 / W26: Synthetic legal documents (clearly marked synthetic)
    if conn.execute("SELECT COUNT(*) FROM legal_document").fetchone()[0] == 0:
        docs = [
            (
                "DOC-JK-162", "norm", "ЖК РФ, ст. 162", "Договор управления многоквартирным домом",
                "synthetic_demo", "2026-01-01",
                "Условия договора управления МКД определяются по общим правилам гражданского законодательства.",
                "По договору управления МКД условия утверждаются решением общего собрания собственников (ОСС) и едины для всех собственников конкретного дома. [СИНТЕТИЧЕСКИЙ КОРПУС — НЕ ДЛЯ ПРОМЫШЛЕННОГО ПРИМЕНЕНИЯ]",
            ),
            (
                "DOC-GK-426", "norm", "ГК РФ, ст. 426", "Публичный договор",
                "synthetic_demo", "2026-01-01",
                "Публичный договор обязывает исполнителя заключить договор с каждым обратившимся на равных условиях.",
                "Квалификация договора управления МКД по ст. 426 ГК РФ требует проверки приоритета специальных норм ЖК РФ (ст. 162) и решения ОСС. [СИНТЕТИЧЕСКИЙ КОРПУС]",
            ),
            (
                "DOC-JK-156", "norm", "ЖК РФ, ст. 156 (ч. 9.2)", "КР на СОИ при отсутствии решения ОСС",
                "synthetic_demo", "2026-01-01",
                "Размер платы за КР на СОИ определяется по показаниям ОДПУ.",
                "Без решения ОСС об оплате по фактическому ОДПУ ежемесячное начисление КР на СОИ ограничено нормативом; годовой перерасчёт проводится по ПП РФ № 92. [СИНТЕТИЧЕСКИЙ КОРПУС]",
            ),
            (
                "DOC-PP-491", "clarification", "ПП РФ № 491, п. 6", "Внутридомовая система отопления",
                "synthetic_demo", "2006-08-13",
                None,
                "В состав общего имущества включается внутридомовая система отопления до первого отключающего устройства. При отсутствии кранов возникает «шов нормы». [СИНТЕТИЧЕСКИЙ КОРПУС]",
            ),
            (
                "DOC-PP-783", "norm", "ПП РФ № 783", "Списание неустоек по 44-ФЗ",
                "synthetic_demo", "2026-01-01",
                None,
                "При полном исполнении контракта списание неустойки до 5% цены контракта является обязанностью заказчика. [СИНТЕТИЧЕСКИЙ КОРПУС]",
            ),
            (
                "DOC-PRAC-01", "practice", "Практика ВС РФ (демо-сводка)", "Добросовестность при пересмотре условий МКД",
                "synthetic_demo", "2026-06-15",
                None,
                "Синтетическая выдержка: оценка отказа УО учитывает ст. 9 ГК РФ, добросовестность и наличие действующего решения ОСС.",
            ),
            (
                "DOC-AUTH-01", "author", "Авторский корпус №1", "Методика диагностики радиатора без кранов",
                "synthetic_demo", "2026-05-18",
                None,
                "Перед ответом необходимо задать вопросы об интересе стороны, акте осмотра и самовольной замене прибора.",
            ),
        ]
        for d in docs:
            conn.execute(
                """
                INSERT INTO legal_document (
                    doc_id, category, ref_code, title, status, edition_date,
                    previous_text, body_text, synthetic_flag, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (*d, now),
            )

    # W06: Synthetic news feed
    if conn.execute("SELECT COUNT(*) FROM news_article").fetchone()[0] == 0:
        news_rows = [
            (
                "NEWS-01", "NEV-101",
                "Практика по договорам управления МКД: разграничение ст. 162 ЖК РФ и ст. 426 ГК РФ",
                "Синтетический вестник ЖКХ", "ЖКХ · Управление МКД", "mkd-public", "high", "2026-12-22",
                "Обзор демо-постановлений: акцент на волеизъявлении ОСС и принципе добросовестности.",
                "Суды полностью запретили применение любых общих положений ГК РФ к договорам управления МКД",
                "DEMO-101",
            ),
            (
                "NEWS-02", "NEV-102",
                "Проект изменений ПП РФ № 92 по порядку перерасчёта КР на СОИ",
                "Демо-монитор НПА", "Законодательство ЖКХ", "soi-pp92", "high", "2026-12-21",
                "Уточняется методика расчёта и роль решения ОСС при начислениях по ОДПУ выше норматива.",
                "Перерасчёт КР на СОИ отменяется для всех домов без исключения",
                "DEMO-102",
            ),
            (
                "NEWS-03", "NEV-103",
                "Ответственность за залив из радиатора без запорных кранов: диагностика до ответа",
                "Синтетическая судебная хроника", "Судебная практика", "radiator-seam", "medium", "2026-12-19",
                "Подчёркнута роль акта осмотра и проверки самовольной замены прибора.",
                "Собственник освобождается от ответственности за залив в любом случае, если нет кранов",
                "DEMO-103",
            ),
        ]
        for n in news_rows:
            conn.execute(
                """
                INSERT INTO news_article (
                    article_id, event_id, content_hash, title, source_name, branch,
                    cluster_key, importance, published_at, summary, claim_to_check,
                    linked_case_id, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?)
                """,
                (n[0], n[1], _hash_text(n[2]), n[2], n[3], n[4], n[5], n[6], n[7], n[8], n[9], n[10], now),
            )

    # W10: Graphs (all 5 types)
    if conn.execute("SELECT COUNT(*) FROM graph_node").fetchone()[0] == 0:
        nodes = [
            # historical
            ("H-1", "historical", "Трактовка публичности (2024)", "rule", "2024-03-10", "DOC-GK-426"),
            ("H-2", "historical", "Сдвиг эксперта (02.05.2026)", "shift", "2026-05-02", "SHIFT-101"),
            ("H-3", "historical", "Внешний акт/обзор (15.06.2026)", "act", "2026-06-15", "DOC-PRAC-01"),
            # normative
            ("N-1", "normative", "ст. 162 ЖК РФ", "norm", "2026-01-01", "DOC-JK-162"),
            ("N-2", "normative", "ст. 426 ГК РФ", "norm", "2026-01-01", "DOC-GK-426"),
            ("N-3", "normative", "ПП РФ № 491, п. 6", "norm", "2006-08-13", "DOC-PP-491"),
            # relations
            ("R-1", "relations", "Собственник / ОСС", "subject", "2026-05-02", "DEMO-101"),
            ("R-2", "relations", "Управляющая организация", "subject", "2026-05-02", "DEMO-101"),
            ("R-3", "relations", "Орган ГЖИ (надзор)", "subject", "2026-05-02", "DEMO-101"),
            # positions
            ("P-1", "positions", "POS-001 (КР на СОИ)", "position", "2026-01-15", "POS-001"),
            ("P-2", "positions", "POS-002 (МКД публичность)", "position", "2026-02-01", "POS-002"),
            ("P-3", "positions", "POS-441 (44-ФЗ № 783)", "position", "2026-01-10", "POS-441"),
            # contradictions
            ("C-1", "contradictions", "Базовый ответ LLM (публичный)", "claim", "2026-05-02", "DEMO-101"),
            ("C-2", "contradictions", "Позиция эксперта (непубличный)", "claim", "2026-05-02", "SHIFT-101"),
            ("C-3", "contradictions", "Шов нормы: радиатор без кранов", "seam", "2026-05-18", "SHIFT-103"),
        ]
        for nd in nodes:
            conn.execute(
                """
                INSERT INTO graph_node (node_id, graph_type, label, kind, time_tag, source_ref, meta_json)
                VALUES (?, ?, ?, ?, ?, ?, '{}')
                """,
                nd,
            )
        edges = [
            ("E-H1", "historical", "H-1", "H-2", "пересмотрено экспертом", "2026-05-02", "SHIFT-101"),
            ("E-H2", "historical", "H-2", "H-3", "опережающая фиксация", "2026-06-15", "DOC-PRAC-01"),
            ("E-N1", "normative", "N-1", "N-2", "специальная норма приоритетнее", "2026-01-01", "DOC-JK-162"),
            ("E-N2", "normative", "N-1", "N-3", "дополняется правилами содержания", "2006-08-13", "DOC-PP-491"),
            ("E-R1", "relations", "R-1", "R-2", "договор управления по решению ОСС", "2026-05-02", "DEMO-101"),
            ("E-R2", "relations", "R-3", "R-2", "лицензионный контроль", "2026-05-02", "DEMO-101"),
            ("E-P1", "positions", "P-2", "P-1", "связано через ЖК РФ", "2026-05-02", "SHIFT-101"),
            ("E-C1", "contradictions", "C-1", "C-2", "конфликт квалификации", "2026-05-02", "SHIFT-101"),
            ("E-C2", "contradictions", "C-2", "C-3", "требует диагностики до ответа", "2026-05-18", "SHIFT-103"),
        ]
        for ed in edges:
            conn.execute(
                """
                INSERT INTO graph_edge (edge_id, graph_type, from_node, to_node, relation_label, time_tag, source_ref)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                ed,
            )

    # W12 / W13 / W14: Library & documents
    if conn.execute("SELECT COUNT(*) FROM workspace_document").fetchone()[0] == 0:
        wdocs = [
            (
                "MAT-01", "article", "Договор управления МКД: от публичности к добросовестности",
                "seed:author-corpus", "Эксперт №1", 2,
                "Условия договора управления МКД утверждаются решением ОСС (ст. 162 ЖК РФ). Автоматическая квалификация по ст. 426 ГК РФ искажает баланс интересов.",
                json.dumps(["DEMO-101", "POS-002"]), 1,
            ),
            (
                "MAT-02", "article", "Радиатор отопления без запорных кранов: шов нормы",
                "seed:author-corpus", "Эксперт №1", 1,
                "До формулирования ответа юрист обязан проверить интерес стороны, акт осмотра и факт самовольной замены прибора.",
                json.dumps(["DEMO-103", "SHIFT-103"]), 1,
            ),
            (
                "MAT-03", "note", "Приватный черновик по КР на СОИ (закрыт для Собирателя)",
                "seed:private-note", "Эксперт №1", 1,
                "Внутренний черновик автора — доступ Собирателя закрыт.",
                json.dumps(["DEMO-102"]), 0,
            ),
        ]
        for wd in wdocs:
            conn.execute(
                """
                INSERT INTO workspace_document (
                    doc_id, doc_kind, title, provenance, author, version_no,
                    body_text, links_json, collector_allowed, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (*wd, now, now),
            )

    # W15: Findings
    if conn.execute("SELECT COUNT(*) FROM workspace_finding").fetchone()[0] == 0:
        conn.execute(
            """
            INSERT INTO workspace_finding (finding_id, title, provenance, author, body_text, links_json, created_at)
            VALUES ('FND-01', 'Сдвиг до внешнего акта в DEMO-101', 'DEMO-101', 'Эксперт №1',
                    'Позиция зафиксирована экспертом 02.05.2026 раньше публикации обзора 15.06.2026.',
                    '["DEMO-101","SHIFT-101"]', ?)
            """,
            (now,),
        )

    # W24: Reference directories
    if conn.execute("SELECT COUNT(*) FROM reference_directory").fetchone()[0] == 0:
        refs = [
            ("REF-R1", "rate", "KEY_RATE_DEMO", "Ключевая ставка (демо-справочник)", "21.00", "2026-01-01", None, "Синтетическое значение для расчётов ст. 395 ГК РФ"),
            ("REF-D1", "deadline", "LIMIT_GENERAL", "Общий срок исковой давности", "3 года (1095 дн.)", "1995-01-01", None, "ст. 196 ГК РФ (демо-справочник)"),
            ("REF-D2", "deadline", "OSS_QUORUM", "Кворум общего собрания собственников", "> 50% голосов", "2005-03-01", None, "ст. 45 ЖК РФ (демо-справочник)"),
            ("REF-C1", "calendar", "RU_HOLIDAYS_DEMO", "Праздничные дни (демо-календарь 2026)", "01-01..01-08, 02-23, 03-08, 05-01, 05-09, 06-12, 11-04", "2026-01-01", "2026-12-31", "Упрощённый производственный календарь (mock)"),
        ]
        for rf in refs:
            conn.execute(
                """
                INSERT INTO reference_directory (
                    entry_id, directory_type, code, label, value, effective_from, effective_to, source_note
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rf,
            )
