"""Synthetic seed data for Stage 05: Professional Profile, History & 5 Graphs (C16-C20)."""

from __future__ import annotations

import json
import sqlite3

from .db import utc_now


def seed_profile_data(conn: sqlite3.Connection) -> None:
    existing = conn.execute("SELECT COUNT(*) AS c FROM profile_object").fetchone()["c"]
    if existing > 0:
        return

    now = utc_now()
    pid = "expert-civil-zhkh"

    # 1. Primary capture: 12 parallel non-blocking tasks (lawyer continues working)
    init_tasks = [
        ("INIT-01", 1, "Подключение источников (Read-Only шлюз)", "sources", "completed", "wave_a", 0, 5, "Подключены кейсы, архив, инструкции, интервью и анкеты без права записи."),
        ("INIT-02", 2, "Инвентаризация источников и прав доступа", "inventory", "completed", "wave_a", 0, 5, "Все 5 синтетических источников проинвентаризированы."),
        ("INIT-03", 3, "Первичное интервью с автором", "interview", "completed", "wave_a", 0, 1, "Зафиксированы базовые ориентиры и мировоззренческие основания, раскрытые автором."),
        ("INIT-04", 4, "Анкеты (не заменяют архив)", "survey", "completed", "wave_a", 0, 1, "Пробелы отмечены явно; архивная проверка продолжается отдельно."),
        ("INIT-05", 5, "Анализ архива консультаций (DEMO-101..201)", "archive", "completed", "wave_b", 0, 4, "Сопоставлены черновики ИИ и правки юриста."),
        ("INIT-06", 6, "Книги, статьи, скиллы и промпты", "authoring", "completed", "wave_b", 0, 3, "Подключены черновики авторской мастерской и релизы SKILL.md."),
        ("INIT-07", 7, "Классификация и оценка значимости", "classify", "completed", "wave_b", 0, 5, "Шум отсеян, выделены ключевые сдвиги и швы нормы."),
        ("INIT-08", 8, "Экстракция единиц знания (unconfirmed)", "extract", "completed", "wave_c", 0, 6, "Все извлечённые кандидаты стартуют со статусом unconfirmed."),
        ("INIT-09", 9, "Восстановление истории и битемпоральности", "history", "completed", "wave_c", 0, 4, "Разделены first_observed_at, emerged_at, law_effective_at и author_confirmed_at."),
        ("INIT-10", 10, "Выявление противоречий и гипотез", "contradictions", "waiting_author", "wave_c", 0, 2, "Открыта гипотеза о возможной переквалификации штрафов по аналогии (требует подтверждения)."),
        ("INIT-11", 11, "Уточняющие вопросы автору", "clarifications", "running", "wave_d", 0, 2, "Параллельно: юрист продолжает работу в кабинете консультаций."),
        ("INIT-12", 12, "Первая подтверждённая редакция слепка", "release", "completed", "wave_d", 0, 1, "Выпущен снимок SNAP-001 (v1.0-initial) и инкрементальный SNAP-002 (v1.1)."),
    ]
    for tid, order, title, cat, status, group, blocks, scnt, note in init_tasks:
        conn.execute(
            """
            INSERT INTO profile_init_task (
                task_id, profile_id, phase_order, title, category, status,
                parallel_group, blocks_lawyer_work, source_count, notes, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (tid, pid, order, title, cat, status, group, blocks, scnt, note, now),
        )

    # 2. Source coverage (NO fabricated absolute completeness percentage!)
    coverage_rows = [
        ("COV-CONSULT", "consultation_edit", 4, 4, 3, 2, 0, "Правки из кабинета консультаций (Read-Only)."),
        ("COV-INTERVIEW", "interview", 2, 2, 2, 1, 0, "Первичное и диагностическое интервью."),
        ("COV-SURVEY", "survey", 1, 1, 1, 1, 0, "Анкета автора (не заменяет архив)."),
        ("COV-ARCHIVE", "book_article_note", 3, 3, 2, 1, 1, "Один черновик отложен как не относящийся к профилю."),
        ("COV-INSTR", "instruction", 2, 2, 2, 2, 0, "Скиллы и промпты с версиями."),
        ("COV-NPA", "npa", 3, 2, 1, 1, 0, "Один акт ожидает верификации редакции."),
    ]
    for cid, stype, conn_c, idx_c, ext_c, rev_c, skip_c, note in coverage_rows:
        conn.execute(
            """
            INSERT INTO profile_source_coverage (
                coverage_id, profile_id, source_type, connected_count, indexed_count,
                extracted_count, reviewed_count, skipped_count, note, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (cid, pid, stype, conn_c, idx_c, ext_c, rev_c, skip_c, note, now),
        )

    # 3. Profile objects (all 9 object_kinds, separated origin/confirmation/actuality, 8 timestamps)
    mkd_ai_compare = {
        "before_ai": "Договор управления МКД является публичным договором по смыслу ст. 426 ГК РФ.",
        "after_ai": "Договор управления МКД НЕ является публичным договором по смыслу ст. 426 ГК РФ; условия утверждает ОСС (ст. 162 ЖК РФ).",
        "model_draft": "По общему правилу УО обязана заключить договор с каждым собственником на типовых условиях (ст. 426 ГК РФ).",
        "author_edit": "Непубличная квалификация: условия утверждает ОСС (ст. 162 ЖК РФ), действуют ст. 9 ГК РФ и добросовестность.",
        "joint_result": "Уточнённая формулировка с оговоркой о недопустимости злоупотребления правом в отношении действующего собственника.",
        "instruction_text": "SKILL.md v1.1: проверять наличие решения ОСС до применения ст. 426 ГК РФ.",
        "style_only_change": False,
        "substantive_shift": True,
        "comparison_note": "Изменилось правовое основание и квалификация (substantive_shift), а не только стиль текста.",
    }

    mkd_alt_causes = [
        {"cause": "practice_change", "weight": "high", "note": "Сдвиг практики ВС РФ и арбитражных судов по ст. 162 ЖК РФ."},
        {"cause": "gradual_migration", "weight": "high", "note": "Постепенное накопление исключений в правках 2024–2026 гг."},
        {"cause": "law_change", "weight": "low", "note": "Внешний акт зафиксирован позже (2026-06-15), чем сдвиг у юриста (2026-05-02)."},
        {"cause": "ai_influence", "weight": "none", "note": "Автор отклонил базовую формулировку ИИ; правка содержательная."},
    ]

    objects = [
        {
            "object_id": "PO-POS-MKD",
            "canonical_key": "pos:zhkh:mkd_management_contract_nature",
            "object_kind": "position",
            "domain_area": "zhkh_civil",
            "title": "Договор управления МКД: квалификация (публичный → непубличный)",
            "summary": "Договор управления МКД НЕ является публичным в смысле ст. 426 ГК РФ: условия утверждаются ОСС (ст. 162 ЖК РФ), применяются свобода договора (ст. 9 ГК РФ) и принцип добросовестности.",
            "payload": {
                "conditions": ["Наличие действующего решения ОСС", "Конкретный МКД"],
                "norms": ["ст. 162 ЖК РФ", "ст. 426 ГК РФ", "ст. 9 ГК РФ"],
                "arguments": ["Условия индивидуальны для конкретного дома и утверждаются ОСС", "УО не вправе в одностороннем порядке менять условия"],
                "exceptions": ["Защита добросовестного собственника от злоупотребления правом"],
                "counterarguments": ["УО обязана работать с собственниками по действующему решению ОСС"],
            },
            "origin_kind": "author_statement",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2024-03-10",
            "first_observed_at": "2026-02-01",
            "emerged_at": "2026-05-02",
            "law_effective_at": "2026-06-15",
            "observed_at": "2026-05-02",
            "author_confirmed_at": "2026-05-05",
            "recorded_at": "2026-05-02",
            "superseded_at": None,
            "current_version": 3,
            "source_ref": "DEMO-101 / SHIFT-101 / INT-01",
            "ai_comparison": mkd_ai_compare,
            "alt_causes": mkd_alt_causes,
            "linked_position_id": "POS-002",
            "linked_shift_id": "SHIFT-101",
        },
        {
            "object_id": "PO-POS-SOI",
            "canonical_key": "pos:zhkh:kr_soi_without_oss",
            "object_kind": "position",
            "domain_area": "zhkh_civil",
            "title": "КР на СОИ без решения ОСС",
            "summary": "Ежемесячное начисление ограничено нормативом (ч. 9.2 ст. 156 ЖК РФ); перерасчёт по итогам года — по ПП РФ № 92.",
            "payload": {
                "conditions": ["Отсутствие решения ОСС об оплате по ОДПУ"],
                "norms": ["ч. 9.2 ст. 156 ЖК РФ", "ПП РФ от 03.02.2022 № 92"],
                "arguments": ["Защита собственника от непредсказуемых ежемесячных скачков"],
                "exceptions": ["Прямое решение ОСС о ежемесячном расчёте по ОДПУ"],
                "counterarguments": ["Наличие ОДПУ само по себе не заменяет решение ОСС"],
            },
            "origin_kind": "author_statement",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2022-09-01",
            "first_observed_at": "2026-01-15",
            "emerged_at": "2022-09-01",
            "law_effective_at": "2022-09-01",
            "observed_at": "2026-01-15",
            "author_confirmed_at": "2026-01-16",
            "recorded_at": "2026-01-15",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "DEMO-102 / POS-001",
            "ai_comparison": {"style_only_change": False, "substantive_shift": False, "comparison_note": "Базовая позиция подтверждена."},
            "alt_causes": [{"cause": "law_change", "weight": "high", "note": "Вступление в силу ПП РФ № 92."}],
            "linked_position_id": "POS-001",
            "linked_shift_id": None,
        },
        {
            "object_id": "PO-POS-RAD",
            "canonical_key": "pos:zhkh:radiator_no_shutoff_valve",
            "object_kind": "position",
            "domain_area": "zhkh_civil",
            "title": "Радиатор отопления без запорных кранов («шов нормы»)",
            "summary": "Без первого отключающего устройства квалификация зависит от интереса клиента, акта осмотра и факта самовольной замены.",
            "payload": {
                "conditions": ["Отсутствие первого отключающего устройства"],
                "norms": ["ст. 14 ГК РФ", "п. 6 ПП РФ № 491"],
                "arguments": ["Формальная норма не закрывает фактическую неопределённость"],
                "exceptions": ["Самовольная замена прибора без проекта"],
                "counterarguments": ["Нахождение внутри квартиры не исключает статус общего имущества"],
            },
            "origin_kind": "author_statement",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2026-05-18",
            "first_observed_at": "2026-05-18",
            "emerged_at": None,
            "law_effective_at": "2006-08-13",
            "observed_at": "2026-05-18",
            "author_confirmed_at": "2026-05-19",
            "recorded_at": "2026-05-18",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "DEMO-103 / SHIFT-103",
            "ai_comparison": {"style_only_change": False, "substantive_shift": True, "comparison_note": "Добавлен обязательный диагностический этап до вывода."},
            "alt_causes": [{"cause": "method_change", "weight": "high", "note": "Норма не менялась, сдвиг на уровне метода."}],
            "linked_position_id": None,
            "linked_shift_id": "SHIFT-103",
        },
        {
            "object_id": "PO-PRIN-GOODFAITH",
            "canonical_key": "prin:civil:good_faith_and_autonomy",
            "object_kind": "principle",
            "domain_area": "cross_domain",
            "title": "Добросовестность и автономия воли сторон",
            "summary": "Оценивать допустимость отказа и условий договора через баланс интересов и недопустимость злоупотребления правом.",
            "payload": {
                "abstraction_level": "high",
                "manifestations": ["Договор управления МКД (ст. 9 ГК РФ)", "Споры о радиаторе (ст. 14 ГК РФ)", "Соразмерность неустойки в 44-ФЗ"],
                "limits": ["Не отменяет императивную норму закона напрямую"],
            },
            "origin_kind": "author_statement",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2026-01-10",
            "first_observed_at": "2026-01-10",
            "emerged_at": None,
            "law_effective_at": "2013-03-01",
            "observed_at": "2026-05-02",
            "author_confirmed_at": "2026-05-05",
            "recorded_at": "2026-05-02",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "DEMO-101 / DEMO-103 / DEMO-201",
            "ai_comparison": {},
            "alt_causes": [],
            "linked_position_id": None,
            "linked_shift_id": "SHIFT-101",
        },
        {
            "object_id": "PO-PRIN-PROP",
            "canonical_key": "prin:cross:proportionality",
            "object_kind": "principle",
            "domain_area": "procurement_44fz",
            "title": "Соразмерность санкций и защита слабой стороны",
            "summary": "Межотраслевой принцип: перенос из ЖКХ (защита собственника) в 44-ФЗ (обязательное списание неустойки по ПП РФ № 783).",
            "payload": {
                "abstraction_level": "high",
                "manifestations": ["Списание неустойки до 5% по ПП РФ № 783", "Ограничение КР на СОИ нормативом"],
                "limits": ["Не применяется при расторжении контракта из-за неисполнения"],
            },
            "origin_kind": "reconstruction",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2018-07-04",
            "first_observed_at": "2026-01-10",
            "emerged_at": None,
            "law_effective_at": "2018-07-04",
            "observed_at": "2026-01-10",
            "author_confirmed_at": "2026-01-12",
            "recorded_at": "2026-01-10",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "DEMO-201 / POS-441",
            "ai_comparison": {},
            "alt_causes": [],
            "linked_position_id": "POS-441",
            "linked_shift_id": None,
        },
        {
            "object_id": "PO-METH-SEAM",
            "canonical_key": "meth:diag:seam_of_norm_questions_first",
            "object_kind": "method",
            "domain_area": "zhkh_civil",
            "title": "Метод «шва нормы»: сначала диагностические вопросы",
            "summary": "Если норма не даёт однозначного ответа, запрещено выдавать готовый вывод до уточнения интереса клиента и доказательств.",
            "payload": {
                "steps": ["Выявить шов нормы", "Уточнить интерес клиента", "Проверить акты осмотра и доказательства", "Сформулировать вывод с оговоркой"],
            },
            "origin_kind": "author_statement",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2026-05-18",
            "first_observed_at": "2026-05-18",
            "emerged_at": "2026-05-18",
            "law_effective_at": None,
            "observed_at": "2026-05-18",
            "author_confirmed_at": "2026-05-19",
            "recorded_at": "2026-05-18",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "DEMO-103 / SHIFT-103",
            "ai_comparison": {},
            "alt_causes": [],
            "linked_position_id": None,
            "linked_shift_id": "SHIFT-103",
        },
        {
            "object_id": "PO-OPER-OSS",
            "canonical_key": "oper:zhkh:check_oss_before_426",
            "object_kind": "operation",
            "domain_area": "zhkh_civil",
            "title": "Операция: проверка решения ОСС до применения ст. 426 ГК РФ",
            "summary": "Вход: текст спора о договоре управления. Условия: МКД. Преобразование: проверить наличие ОСС. Выход: квалификация непубличный/исключение.",
            "payload": {
                "input": "Спор об условиях договора управления МКД",
                "conditions": ["Объект является многоквартирным домом"],
                "transformation": "Проверка наличия и содержания решения ОСС по ст. 162 ЖК РФ",
                "output": "Квалификация договора + проверка риска злоупотребления правом",
            },
            "origin_kind": "instruction",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2026-05-02",
            "first_observed_at": "2026-05-02",
            "emerged_at": None,
            "law_effective_at": None,
            "observed_at": "2026-05-02",
            "author_confirmed_at": "2026-05-05",
            "recorded_at": "2026-05-02",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "SKILL.md v1.1",
            "ai_comparison": {},
            "alt_causes": [],
            "linked_position_id": "POS-002",
            "linked_shift_id": "SHIFT-101",
        },
        {
            "object_id": "PO-DIAG-RAD",
            "canonical_key": "diag:zhkh:radiator_questions",
            "object_kind": "diagnostic",
            "domain_area": "zhkh_civil",
            "title": "Диагностика: 3 вопроса до вывода по радиатору",
            "summary": "1) Чей интерес защищаем? 2) Было ли первое отключающее устройство и акт осмотра? 3) Была ли самовольная замена без проекта?",
            "payload": {
                "questions": [
                    "Чей интерес мы защищаем: собственника или УО?",
                    "Имелось ли первое отключающее устройство и акт осмотра?",
                    "Подтверждается ли самовольная замена радиатора без проекта?",
                ],
            },
            "origin_kind": "author_statement",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2026-05-18",
            "first_observed_at": "2026-05-18",
            "emerged_at": None,
            "law_effective_at": None,
            "observed_at": "2026-05-18",
            "author_confirmed_at": "2026-05-19",
            "recorded_at": "2026-05-18",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "SHIFT-103",
            "ai_comparison": {},
            "alt_causes": [],
            "linked_position_id": None,
            "linked_shift_id": "SHIFT-103",
        },
        {
            "object_id": "PO-WV-01",
            "canonical_key": "worldview:author:disclosed_rigor",
            "object_kind": "worldview",
            "domain_area": "cross_domain",
            "title": "Основание (раскрыто автором): приоритет фактической добросовестности над формализмом",
            "summary": "Фиксируется строго потому, что явно раскрыто автором в первичном интервью (author_disclosed=true).",
            "payload": {"disclosure_basis": "Первичное интервью INIT-03", "inferred": False},
            "origin_kind": "author_statement",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 1,
            "source_created_at": "2026-01-10",
            "first_observed_at": "2026-01-10",
            "emerged_at": None,
            "law_effective_at": None,
            "observed_at": "2026-01-10",
            "author_confirmed_at": "2026-01-10",
            "recorded_at": "2026-01-10",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "INIT-03 / Интервью",
            "ai_comparison": {},
            "alt_causes": [],
            "linked_position_id": None,
            "linked_shift_id": None,
        },
        {
            "object_id": "PO-KNOW-01",
            "canonical_key": "know:zhkh:oss_protocol_evidence",
            "object_kind": "knowledge",
            "domain_area": "zhkh_civil",
            "title": "Знание: протокол ОСС как доказательство условий договора",
            "summary": "При споре о тарифах и условиях управления МКД ключевым доказательством выступает протокол ОСС с кворумом.",
            "payload": {"tags": ["ОСС", "доказательство", "ст. 162 ЖК РФ"]},
            "origin_kind": "joint_result",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2026-02-10",
            "first_observed_at": "2026-02-10",
            "emerged_at": None,
            "law_effective_at": None,
            "observed_at": "2026-02-10",
            "author_confirmed_at": "2026-02-12",
            "recorded_at": "2026-02-10",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "Архив DEMO-101",
            "ai_comparison": {},
            "alt_causes": [],
            "linked_position_id": None,
            "linked_shift_id": None,
        },
        {
            "object_id": "PO-EVT-01",
            "canonical_key": "evt:zhkh:shift_101_recorded",
            "object_kind": "event",
            "domain_area": "zhkh_civil",
            "title": "Событие: опережающая фиксация сдвига SHIFT-101",
            "summary": "02.05.2026 зафиксирован сдвиг раньше внешнего акта (15.06.2026).",
            "payload": {"shift_id": "SHIFT-101", "recorded_before_valid": True},
            "origin_kind": "reconstruction",
            "confirmation_status": "confirmed",
            "actuality_status": "historical",
            "author_disclosed": 0,
            "source_created_at": "2026-05-02",
            "first_observed_at": "2026-05-02",
            "emerged_at": "2026-05-02",
            "law_effective_at": "2026-06-15",
            "observed_at": "2026-05-02",
            "author_confirmed_at": "2026-05-05",
            "recorded_at": "2026-05-02",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "SHIFT-101",
            "ai_comparison": {},
            "alt_causes": [],
            "linked_position_id": None,
            "linked_shift_id": "SHIFT-101",
        },
        {
            "object_id": "PO-HIST-01",
            "canonical_key": "hist:zhkh:mkd_evolution_summary",
            "object_kind": "history_entry",
            "domain_area": "zhkh_civil",
            "title": "Запись истории: 3 этапа эволюции позиции по МКД (2024 → 2026)",
            "summary": "v1 (аналогия с публичным договором) → v2 (промежуточное ограничение при отсутствии ОСС) → v3 (непубличная модель с принципом добросовестности).",
            "payload": {"versions": [1, 2, 3], "target_object_id": "PO-POS-MKD"},
            "origin_kind": "reconstruction",
            "confirmation_status": "confirmed",
            "actuality_status": "current",
            "author_disclosed": 0,
            "source_created_at": "2024-03-10",
            "first_observed_at": "2026-02-01",
            "emerged_at": None,
            "law_effective_at": "2026-06-15",
            "observed_at": "2026-05-05",
            "author_confirmed_at": "2026-05-05",
            "recorded_at": "2026-05-05",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "PO-POS-MKD (v1-v3)",
            "ai_comparison": {},
            "alt_causes": mkd_alt_causes,
            "linked_position_id": "POS-002",
            "linked_shift_id": "SHIFT-101",
        },
        {
            "object_id": "PO-HYP-001",
            "canonical_key": "hyp:zhkh:style_only_proposal",
            "object_kind": "knowledge",
            "domain_area": "zhkh_civil",
            "title": "Гипотеза ИИ (не подтверждена): перенести оговорку об ОСС на прямые договоры с РСО",
            "summary": "Предложение ИИ на основе сходства формулировок. Не может быть утверждено автоматически — ожидает решения автора.",
            "payload": {"hypothesis": True, "auto_confirm_forbidden": True},
            "origin_kind": "ai_proposal",
            "confirmation_status": "unconfirmed",
            "actuality_status": "under_review",
            "author_disclosed": 0,
            "source_created_at": "2026-05-20",
            "first_observed_at": "2026-05-20",
            "emerged_at": None,
            "law_effective_at": None,
            "observed_at": "2026-05-20",
            "author_confirmed_at": None,
            "recorded_at": "2026-05-20",
            "superseded_at": None,
            "current_version": 1,
            "source_ref": "collector_hypothesis:HYP-SEED-1",
            "ai_comparison": {
                "before_ai": "Прямые договоры с РСО регулируются отдельными правилами.",
                "after_ai": "Предложение применить аналогию с ОСС.",
                "style_only_change": True,
                "substantive_shift": False,
                "comparison_note": "Только гипотеза ИИ — без подтверждения автора не входит в слепок.",
            },
            "alt_causes": [{"cause": "insufficient_data", "weight": "high", "note": "Недостаточно практики."}],
            "linked_position_id": None,
            "linked_shift_id": None,
        },
    ]

    for o in objects:
        conn.execute(
            """
            INSERT INTO profile_object (
                object_id, profile_id, canonical_key, object_kind, domain_area,
                title, summary, payload_json,
                origin_kind, confirmation_status, actuality_status, author_disclosed,
                source_created_at, first_observed_at, emerged_at, law_effective_at,
                observed_at, author_confirmed_at, recorded_at, superseded_at,
                current_version, source_ref, ai_comparison_json, alt_causes_json,
                linked_position_id, linked_shift_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                o["object_id"], pid, o["canonical_key"], o["object_kind"], o["domain_area"],
                o["title"], o["summary"], json.dumps(o["payload"], ensure_ascii=False),
                o["origin_kind"], o["confirmation_status"], o["actuality_status"], o["author_disclosed"],
                o["source_created_at"], o["first_observed_at"], o["emerged_at"], o["law_effective_at"],
                o["observed_at"], o["author_confirmed_at"], o["recorded_at"], o["superseded_at"],
                o["current_version"], o["source_ref"], json.dumps(o["ai_comparison"], ensure_ascii=False),
                json.dumps(o["alt_causes"], ensure_ascii=False),
                o["linked_position_id"], o["linked_shift_id"], now, now,
            ),
        )

    # 4. Append-only version history (including 3-step gradual shift of PO-POS-MKD)
    mkd_versions = [
        (
            "PO-POS-MKD", 1,
            "Договор управления МКД: аналогия с публичным договором",
            "В ранней практике договор управления МКД рассматривался по аналогии с публичным (ст. 426 ГК РФ).",
            json.dumps({"norms": ["ст. 426 ГК РФ", "ст. 162 ЖК РФ"], "exceptions": []}, ensure_ascii=False),
            "author_statement", "confirmed", "superseded",
            "Первичная базовая фиксация позиции (v1).",
            "law_change",
            json.dumps([{"cause": "law_change", "note": "Исходная трактовка ст. 426 ГК РФ."}], ensure_ascii=False),
            "POS-002 (baseline)", "expert-civil-zhkh", "2024-03-10", "2026-02-01", "2026-02-01", "2025-11-20", now,
        ),
        (
            "PO-POS-MKD", 2,
            "Договор управления МКД: промежуточное сомнение и оговорки об ОСС",
            "Промежуточная редакция: отказ возможен при отсутствии решения ОСС; требуется дополнительная проверка практики ВС РФ.",
            json.dumps({"norms": ["ст. 162 ЖК РФ", "ст. 426 ГК РФ"], "exceptions": ["Отсутствие решения ОСС"]}, ensure_ascii=False),
            "reconstruction", "revised", "superseded",
            "Промежуточный сдвиг по результатам архивного анализа и практики.",
            "gradual_migration",
            json.dumps(mkd_alt_causes[:2], ensure_ascii=False),
            "Архив консультаций 2025", "expert-civil-zhkh", "2025-11-20", "2025-11-20", "2025-11-25", "2026-05-02", now,
        ),
        (
            "PO-POS-MKD", 3,
            "Договор управления МКД: квалификация (публичный → непубличный)",
            "Договор управления МКД НЕ является публичным в смысле ст. 426 ГК РФ: условия утверждаются ОСС (ст. 162 ЖК РФ), применяются свобода договора (ст. 9 ГК РФ) и принцип добросовестности.",
            json.dumps(objects[0]["payload"], ensure_ascii=False),
            "author_statement", "confirmed", "current",
            "Подтверждён автором после интервью SHIFT-101; старая версия сохранена в истории.",
            "practice_change",
            json.dumps(mkd_alt_causes, ensure_ascii=False),
            "DEMO-101 / SHIFT-101 / INT-01", "expert-civil-zhkh", "2026-06-15", "2026-05-02", "2026-05-05", None, now,
        ),
    ]
    for row in mkd_versions:
        conn.execute(
            """
            INSERT INTO profile_object_version (
                object_id, version_no, title, summary, payload_json,
                origin_kind, confirmation_status, actuality_status,
                change_reason, cause_kind, alt_causes_json, source_ref,
                author_confirmed_by, law_effective_at, recorded_at,
                author_confirmed_at, superseded_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            row,
        )

    # Initial v1 version rows for all other objects
    for o in objects[1:]:
        conn.execute(
            """
            INSERT INTO profile_object_version (
                object_id, version_no, title, summary, payload_json,
                origin_kind, confirmation_status, actuality_status,
                change_reason, cause_kind, alt_causes_json, source_ref,
                author_confirmed_by, law_effective_at, recorded_at,
                author_confirmed_at, superseded_at, created_at
            ) VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                o["object_id"], o["title"], o["summary"], json.dumps(o["payload"], ensure_ascii=False),
                o["origin_kind"], o["confirmation_status"], o["actuality_status"],
                "Первичная регистрация объекта в едином непрерывном профиле.",
                o["alt_causes"][0]["cause"] if o["alt_causes"] else "insufficient_data",
                json.dumps(o["alt_causes"], ensure_ascii=False),
                o["source_ref"],
                "expert-civil-zhkh" if o["confirmation_status"] == "confirmed" else None,
                o["law_effective_at"], o["recorded_at"], o["author_confirmed_at"], o["superseded_at"], now,
            ),
        )

    # 5. Profile snapshots (continuous single model, NO fabricated completeness %)
    snapshots = [
        (
            "SNAP-001", "v1.0-initial", "initial_confirmed",
            "Первая подтверждённая редакция слепка",
            "Базовый снимок после первичного снятия и интервью (гипотезы исключены).",
            11, 1,
            {"PO-POS-MKD": 1, "PO-POS-SOI": 1, "PO-POS-RAD": 1, "PO-PRIN-GOODFAITH": 1, "PO-PRIN-PROP": 1, "PO-METH-SEAM": 1},
            {"connected_sources": 15, "reviewed_sources": 8, "note": "Абсолютный процент полноты не вычисляется."},
            "expert-civil-zhkh",
        ),
        (
            "SNAP-002", "v1.1", "incremental_release",
            "Инкрементальный релиз после постепенного сдвига по МКД",
            "Обновлена позиция PO-POS-MKD до v3 (публичный → непубличный), версии v1 и v2 сохранены в истории.",
            12, 1,
            {"PO-POS-MKD": 3, "PO-POS-SOI": 1, "PO-POS-RAD": 1, "PO-PRIN-GOODFAITH": 1, "PO-PRIN-PROP": 1, "PO-METH-SEAM": 1},
            {"connected_sources": 15, "reviewed_sources": 8, "note": "Абсолютный процент полноты не вычисляется."},
            "expert-civil-zhkh",
        ),
    ]
    for sid, vlabel, skind, title, clog, conf_c, unconf_c, obj_vers, cov_sum, rel_by in snapshots:
        conn.execute(
            """
            INSERT INTO profile_snapshot (
                snapshot_id, profile_id, version_label, snapshot_kind, title, changelog,
                confirmed_object_count, unconfirmed_excluded_count, object_versions_json,
                coverage_summary_json, absolute_completeness_pct, released_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
            """,
            (
                sid, pid, vlabel, skind, title, clog,
                conf_c, unconf_c,
                json.dumps(obj_vers, ensure_ascii=False),
                json.dumps(cov_sum, ensure_ascii=False),
                rel_by, now,
            ),
        )

    # 6. Five separate profile graphs (strictly separate from W10 legal graphs)
    nodes = [
        # Graph 1: sources
        ("GN-SRC-1", "sources", "source", "DEMO-101 (правка юриста)", "zhkh_civil", "PO-POS-MKD", "author_statement", "reviewed", "2026-05-02", "2026-05-02", "DEMO-101"),
        ("GN-SRC-2", "sources", "source", "Интервью INIT-03", "zhkh_civil", "PO-WV-01", "author_statement", "reviewed", "2026-01-10", "2026-01-10", "INIT-03"),
        ("GN-SRC-3", "sources", "source", "SKILL.md v1.1 (инструкция)", "zhkh_civil", "PO-OPER-OSS", "instruction", "reviewed", "2026-05-02", "2026-05-02", "SKILL.md"),
        ("GN-SRC-4", "sources", "source", "DEMO-103 (залив / радиатор)", "zhkh_civil", "PO-POS-RAD", "author_statement", "reviewed", "2026-05-18", "2026-05-18", "DEMO-103"),
        ("GN-SRC-5", "sources", "source", "Гипотеза ИИ (не подтверждена)", "zhkh_civil", "PO-HYP-001", "ai_proposal", "unconfirmed", None, "2026-05-20", "HYP-SEED-1"),

        # Graph 2: positions
        ("GN-POS-1", "positions", "position", "PO-POS-MKD (v3: непубличный)", "zhkh_civil", "PO-POS-MKD", "author_statement", "confirmed", "2026-06-15", "2026-05-02", "DEMO-101"),
        ("GN-POS-2", "positions", "position", "PO-POS-SOI (КР на СОИ)", "zhkh_civil", "PO-POS-SOI", "author_statement", "confirmed", "2022-09-01", "2026-01-15", "DEMO-102"),
        ("GN-POS-3", "positions", "position", "PO-POS-RAD (шов нормы)", "zhkh_civil", "PO-POS-RAD", "author_statement", "confirmed", "2006-08-13", "2026-05-18", "DEMO-103"),
        ("GN-POS-4", "positions", "position", "POS-441 (44-ФЗ неустойка)", "procurement_44fz", "PO-PRIN-PROP", "author_statement", "confirmed", "2018-07-04", "2026-01-10", "DEMO-201"),

        # Graph 3: principles
        ("GN-PRN-1", "principles", "principle", "Добросовестность и автономия воли", "cross_domain", "PO-PRIN-GOODFAITH", "author_statement", "confirmed", "2013-03-01", "2026-05-02", "ст. 9 ГК РФ"),
        ("GN-PRN-2", "principles", "principle", "Соразмерность и защита слабой стороны", "cross_domain", "PO-PRIN-PROP", "reconstruction", "confirmed", "2018-07-04", "2026-01-10", "ПП РФ № 783"),
        ("GN-PRN-3", "principles", "worldview", "Приоритет сути над формализмом", "cross_domain", "PO-WV-01", "author_statement", "confirmed", None, "2026-01-10", "INIT-03"),

        # Graph 4: methods_operations
        ("GN-MET-1", "methods_operations", "method", "Метод «шва нормы»", "zhkh_civil", "PO-METH-SEAM", "author_statement", "confirmed", None, "2026-05-18", "SHIFT-103"),
        ("GN-MET-2", "methods_operations", "operation", "Проверка ОСС до ст. 426 ГК РФ", "zhkh_civil", "PO-OPER-OSS", "instruction", "confirmed", None, "2026-05-02", "SKILL.md v1.1"),
        ("GN-MET-3", "methods_operations", "diagnostic", "3 вопроса до вывода по радиатору", "zhkh_civil", "PO-DIAG-RAD", "author_statement", "confirmed", None, "2026-05-18", "SHIFT-103"),

        # Graph 5: history
        ("GN-HIS-1", "history", "version", "MKD v1 (2024: публичный)", "zhkh_civil", "PO-POS-MKD", "author_statement", "superseded", "2024-03-10", "2026-02-01", "POS-002 baseline"),
        ("GN-HIS-2", "history", "version", "MKD v2 (2025: сомнение/ОСС)", "zhkh_civil", "PO-POS-MKD", "reconstruction", "superseded", "2025-11-20", "2025-11-20", "Архив 2025"),
        ("GN-HIS-3", "history", "version", "MKD v3 (2026: непубличный)", "zhkh_civil", "PO-POS-MKD", "author_statement", "confirmed", "2026-06-15", "2026-05-02", "SHIFT-101"),
        ("GN-HIS-4", "history", "event", "Событие: опережающий сдвиг 02.05", "zhkh_civil", "PO-EVT-01", "reconstruction", "confirmed", "2026-06-15", "2026-05-02", "SHIFT-101"),
    ]
    for nid, gkind, nkind, label, dom, ref_id, origin, st, vtime, rtime, sref in nodes:
        conn.execute(
            """
            INSERT INTO profile_graph_node (
                node_id, profile_id, graph_kind, node_kind, label, domain_area,
                ref_object_id, origin_kind, status, valid_time, recorded_at,
                source_ref, meta_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '{}', ?)
            """,
            (nid, pid, gkind, nkind, label, dom, ref_id, origin, st, vtime, rtime, sref, now),
        )

    edges = [
        # sources
        ("GE-SRC-1", "sources", "GN-SRC-1", "GN-SRC-3", "derived_from", "упаковано в SKILL.md", "author_statement", "confirmed", "2026-05-02", "2026-05-02", "SHIFT-101"),
        ("GE-SRC-2", "sources", "GN-SRC-2", "GN-SRC-1", "evidenced_by", "подтверждено интервью", "author_statement", "confirmed", "2026-01-10", "2026-05-02", "INIT-03"),
        ("GE-SRC-3", "sources", "GN-SRC-4", "GN-SRC-5", "contradicts", "проверяется гипотеза", "ai_proposal", "unconfirmed", None, "2026-05-20", "HYP-SEED-1"),

        # positions
        ("GE-POS-1", "positions", "GN-POS-1", "GN-POS-2", "general_to_concrete", "общий принцип ОСС", "author_statement", "confirmed", "2026-05-02", "2026-05-02", "DEMO-101"),
        ("GE-POS-2", "positions", "GN-POS-2", "GN-POS-4", "cross_domain", "межотраслевой перенос (ЖКХ → 44-ФЗ)", "reconstruction", "confirmed", "2018-07-04", "2026-01-10", "DEMO-201"),
        ("GE-POS-3", "positions", "GN-POS-3", "GN-POS-1", "evidenced_by", "общий принцип добросовестности", "author_statement", "confirmed", "2026-05-18", "2026-05-18", "DEMO-103"),

        # principles
        ("GE-PRN-1", "principles", "GN-PRN-3", "GN-PRN-1", "concrete_to_general", "мировоззренческое основание", "author_statement", "confirmed", None, "2026-01-10", "INIT-03"),
        ("GE-PRN-2", "principles", "GN-PRN-1", "GN-PRN-2", "cross_domain", "перенос между ЖКХ и 44-ФЗ", "reconstruction", "confirmed", "2018-07-04", "2026-01-10", "POS-441"),

        # methods_operations
        ("GE-MET-1", "methods_operations", "GN-MET-1", "GN-MET-3", "uses_method", "порождает диагностику", "author_statement", "confirmed", None, "2026-05-18", "SHIFT-103"),
        ("GE-MET-2", "methods_operations", "GN-MET-2", "GN-MET-1", "applies_principle", "применяет проверку до вывода", "instruction", "confirmed", None, "2026-05-02", "SKILL.md v1.1"),

        # history
        ("GE-HIS-1", "history", "GN-HIS-1", "GN-HIS-2", "version_of", "v1 → v2 (промежуточный сдвиг)", "reconstruction", "superseded", "2025-11-20", "2025-11-20", "Архив 2025"),
        ("GE-HIS-2", "history", "GN-HIS-2", "GN-HIS-3", "version_of", "v2 → v3 (подтверждён автором)", "author_statement", "confirmed", "2026-06-15", "2026-05-05", "SHIFT-101"),
        ("GE-HIS-3", "history", "GN-HIS-4", "GN-HIS-3", "caused_by", "опережающий сдвиг практики", "reconstruction", "confirmed", "2026-05-02", "2026-05-02", "SHIFT-101"),
    ]
    for eid, gkind, src_n, tgt_n, ekind, label, origin, st, vtime, rtime, sref in edges:
        conn.execute(
            """
            INSERT INTO profile_graph_edge (
                edge_id, profile_id, graph_kind, source_node_id, target_node_id,
                edge_kind, label, origin_kind, status, valid_time, recorded_at, source_ref, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (eid, pid, gkind, src_n, tgt_n, ekind, label, origin, st, vtime, rtime, sref, now),
        )
