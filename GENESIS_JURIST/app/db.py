"""SQLite storage and synthetic seed data for GigaLegal_Demo_2026."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = ROOT_DIR / "data" / "demo.sqlite3"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS profile (
    profile_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    domain TEXT NOT NULL,
    author_label TEXT NOT NULL,
    current_version TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workplace_case (
    case_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    sanitized_text TEXT NOT NULL,
    pii_findings_json TEXT NOT NULL,
    base_ai_answer TEXT NOT NULL,
    lawyer_answer TEXT NOT NULL,
    suggested_edit TEXT NOT NULL,
    references_json TEXT NOT NULL,
    calc_defaults_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'in_progress',
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS position (
    position_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    title TEXT NOT NULL,
    rule_text TEXT NOT NULL,
    legal_basis TEXT NOT NULL,
    all_terms_json TEXT NOT NULL,
    exclude_terms_json TEXT NOT NULL,
    status TEXT NOT NULL,          -- pending | confirmed | deferred | rejected | needs_review | superseded
    temporal TEXT NOT NULL,        -- current | historical
    version INTEGER NOT NULL DEFAULT 1,
    source_channel TEXT NOT NULL DEFAULT 'baseline', -- baseline | workplace_edit | interview | publication
    source_case_id TEXT,
    diff_summary TEXT,
    review_reason TEXT,
    valid_time TEXT,
    recorded_time TEXT,
    claim TEXT,
    ground TEXT,
    warrant TEXT,
    rebuttal TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS shift_object (
    shift_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    case_id TEXT,
    title TEXT NOT NULL,
    shift_kind TEXT NOT NULL,              -- norm_shift | method_seam
    valid_time TEXT NOT NULL,              -- дата внешнего акта / изменения права РФ
    recorded_time TEXT NOT NULL,           -- дата сдвига у юриста
    claim TEXT NOT NULL,                   -- тезис
    ground TEXT NOT NULL,                  -- основание / норма РФ
    warrant TEXT NOT NULL,                 -- мост (принцип права РФ)
    rebuttal TEXT NOT NULL,                -- оговорка / «шов нормы»
    diagnostic_questions_json TEXT NOT NULL,
    interrupt_decision TEXT NOT NULL,      -- silent_log | ask_lawyer
    affected_nodes_count INTEGER NOT NULL DEFAULT 0,
    linked_position_ids_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',   -- open | interviewed | packaged | published
    summary TEXT,
    interview_answer TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS position_event (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL,
    position_id TEXT,
    event_type TEXT NOT NULL,  -- CONFLICT_DETECTED | BITEMPORAL_CHECKED | SELF_CHECK_DONE | INTERVIEW_CAPTURED | SHIFT_PACKAGED | RELEASE_PUBLISHED
    valid_time TEXT,
    recorded_time TEXT,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS skill_release (
    release_id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL,
    version TEXT NOT NULL,
    position_count INTEGER NOT NULL,
    token_estimate INTEGER NOT NULL,
    skill_markdown TEXT NOT NULL,
    changelog TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS audit_event (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    action TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS api_usage_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_name TEXT NOT NULL,
    transport TEXT NOT NULL,       -- REST | MCP
    endpoint TEXT NOT NULL,
    profile_id TEXT NOT NULL,
    profile_version TEXT NOT NULL,
    matched_positions_json TEXT NOT NULL,
    query_text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def connect(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path = DEFAULT_DB_PATH, force_reset: bool = False) -> None:
    if force_reset and db_path.exists():
        db_path.unlink()
        for suffix in ("-wal", "-shm"):
            sidecar = db_path.with_name(db_path.name + suffix)
            if sidecar.exists():
                sidecar.unlink()
    conn = connect(db_path)
    try:
        from .migrations import apply_migrations
        from .workplace_seed import seed_workplace_data
        from .intellectual_seed import seed_intellectual_data
        from .collector_seed import seed_collector_data
        from .profile_seed import seed_profile_data
        from .output_seed import seed_output_data
        from .demo_seed import seed_demo_engine_data

        apply_migrations(conn)
        existing = conn.execute("SELECT COUNT(*) AS cnt FROM profile").fetchone()["cnt"]
        if existing == 0:
            _seed_synthetic_data(conn)
        seed_workplace_data(conn)
        seed_intellectual_data(conn)
        seed_collector_data(conn)
        seed_profile_data(conn)
        seed_output_data(conn)
        seed_demo_engine_data(conn)
        conn.commit()
    finally:
        conn.close()


def _seed_synthetic_data(conn: sqlite3.Connection) -> None:
    now = utc_now()

    profiles = [
        (
            "expert-civil-zhkh",
            "ЖКХ и гражданско-правовая практика РФ",
            "Гражданское право / ЖКХ / Договорная практика",
            "Эксперт №1 (Синтетический профиль)",
            "v1.0",
            now,
        ),
        (
            "expert-procurement-44fz",
            "Госзакупки 44-ФЗ и списание неустойки",
            "Контрактная система / 44-ФЗ",
            "Эксперт №2 (Синтетический профиль)",
            "v1.0",
            now,
        ),
    ]
    conn.executemany(
        """
        INSERT INTO profile (profile_id, title, domain, author_label, current_version, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        profiles,
    )

    cases = [
        {
            "case_id": "DEMO-101",
            "profile_id": "expert-civil-zhkh",
            "title": "Договор управления МКД: сдвиг «публичный → непубличный»",
            "category": "Жилищное право (ЖКХ)",
            "raw_text": (
                "Управляющая организация ООО «ДомСервис-Синтез» (ИНН 7700987654, представитель: Сергей Волков, "
                "+7-900-000-00-01) отказалась заключить договор управления с собственником на условиях старой "
                "типовой оферты без решения ОСС. Базовая модель опирается на старую трактовку о публичном "
                "характере договора управления МКД (ст. 426 ГК РФ). Применяется ли режим публичного договора?"
            ),
            "sanitized_text": (
                "Управляющая организация [ОРГАНИЗАЦИЯ_1] (ИНН [ИНН_СКРЫТ], представитель: [ФИО_СКРЫТО], "
                "[ТЕЛЕФОН_СКРЫТ]) отказалась заключить договор управления с собственником на условиях старой "
                "типовой оферты без решения ОСС. Базовая модель опирается на старую трактовку о публичном "
                "характере договора управления МКД (ст. 426 ГК РФ). Применяется ли режим публичного договора?"
            ),
            "pii_findings_json": json.dumps(
                [
                    {"type": "ORG", "original": "ООО «ДомСервис-Синтез»", "masked": "[ОРГАНИЗАЦИЯ_1]"},
                    {"type": "INN", "original": "7700987654", "masked": "[ИНН_СКРЫТ]"},
                    {"type": "PERSON", "original": "Сергей Волков", "masked": "[ФИО_СКРЫТО]"},
                    {"type": "PHONE", "original": "+7-900-000-00-01", "masked": "[ТЕЛЕФОН_СКРЫТ]"},
                ],
                ensure_ascii=False,
            ),
            "base_ai_answer": (
                "Договор управления МКД является публичным договором по смыслу ст. 426 ГК РФ. "
                "Управляющая организация обязана заключить его с каждым обратившимся собственником "
                "на одинаковых условиях, а отказ является неправомерным."
            ),
            "lawyer_answer": (
                "Договор управления МКД является публичным договором по смыслу ст. 426 ГК РФ. "
                "Управляющая организация обязана заключить его с каждым обратившимся собственником "
                "на одинаковых условиях, а отказ является неправомерным."
            ),
            "suggested_edit": (
                "Договор управления МКД НЕ является публичным договором в смысле ст. 426 ГК РФ: "
                "его условия утверждаются решением общего собрания собственников (ст. 162 ЖК РФ) "
                "и действуют для конкретного МКД. Сдвиг к непубличной квалификации учитывает свободу "
                "договора (ст. 9 ГК РФ) и принцип добросовестности; при этом УО не вправе злоупотреблять "
                "правом при пересмотре действующих условий для добросовестного собственника."
            ),
            "references_json": json.dumps(
                [
                    {
                        "ref": "ст. 162 ЖК РФ",
                        "doc_exists": True,
                        "unit_exists": True,
                        "edition_applicable": True,
                        "semantic_support": True,
                        "corporate_available": True,
                        "anchor_verified": True,
                        "source_url": "https://publication.pravo.gov.ru/demo/jk-162",
                        "quote": "По договору управления многоквартирным домом одна сторона (управляющая организация) по заданию другой стороны (собственников помещений) обязуется выполнять работы и оказывать услуги...",
                    },
                    {
                        "ref": "ст. 426 ГК РФ",
                        "doc_exists": True,
                        "unit_exists": True,
                        "edition_applicable": True,
                        "semantic_support": True,
                        "corporate_available": True,
                        "anchor_verified": True,
                        "source_url": "https://publication.pravo.gov.ru/demo/gk-426",
                        "quote": "Публичным договором признается договор, заключенный лицом, осуществляющим предпринимательскую деятельность, и устанавливающий его обязанности по продаже товаров, выполнению работ или оказанию услуг, которые такое лицо должно осуществлять в отношении каждого...",
                    },
                    {
                        "ref": "ст. 9 ГК РФ",
                        "doc_exists": True,
                        "unit_exists": True,
                        "edition_applicable": True,
                        "semantic_support": True,
                        "corporate_available": True,
                        "anchor_verified": True,
                        "source_url": "https://publication.pravo.gov.ru/demo/gk-9",
                        "quote": "Граждане и юридические лица по своему усмотрению осуществляют принадлежащие им гражданские права.",
                    },
                ],
                ensure_ascii=False,
            ),
            "calc_defaults_json": json.dumps(
                {"principal": "1500000.00", "days": 45, "annual_rate_pct": "21.00", "penalty_daily_pct": "0.10"}
            ),
        },
        {
            "case_id": "DEMO-103",
            "profile_id": "expert-civil-zhkh",
            "title": "Радиатор отопления без запорных кранов («шов нормы»)",
            "category": "Жилищное право (ЖКХ)",
            "raw_text": (
                "В квартире (собственник [ФИО_СКРЫТО]) произошёл залив из-за разрыва радиатора отопления. "
                "Первого отключающего устройства (запорного крана) на ответвлении нет. Внешняя норма "
                "не менялась, однако исход спора зависит от того, чей интерес защищается и можно ли "
                "квалифицировать элемент как часть общего имущества (ст. 14 ГК РФ, добросовестность)."
            ),
            "sanitized_text": (
                "В квартире (собственник [ФИО_СКРЫТ]) произошёл залив из-за разрыва радиатора отопления. "
                "Первого отключающего устройства (запорного крана) на ответвлении нет. Внешняя норма "
                "не менялась, однако исход спора зависит от того, чей интерес защищается и можно ли "
                "квалифицировать элемент как часть общего имущества (ст. 14 ГК РФ, добросовестность)."
            ),
            "pii_findings_json": json.dumps(
                [{"type": "PERSON", "original": "Алексей Соколов", "masked": "[ФИО_СКРЫТО]"}],
                ensure_ascii=False,
            ),
            "base_ai_answer": (
                "Если радиатор находится внутри квартиры, ответственность за него несёт собственник помещения. "
                "Управляющая организация отвечает только за стояки за пределами жилого помещения."
            ),
            "lawyer_answer": (
                "Если радиатор находится внутри квартиры, ответственность за него несёт собственник помещения. "
                "Управляющая организация отвечает только за стояки за пределами жилого помещения."
            ),
            "suggested_edit": (
                "При отсутствии первого отключающего устройства (запорных кранов) радиатор отопления "
                "рассматривается на «шве нормы» между общедомовым и личным имуществом. "
                "До формулирования вывода ИИ обязан задать диагностические вопросы об интересе клиента, "
                "наличии акта осмотра и факте самовольной замены прибора (ст. 14 ГК РФ, принцип добросовестности)."
            ),
            "references_json": json.dumps(
                [
                    {
                        "ref": "ст. 14 ГК РФ",
                        "doc_exists": True,
                        "unit_exists": True,
                        "edition_applicable": True,
                        "semantic_support": True,
                        "corporate_available": True,
                        "anchor_verified": True,
                        "source_url": "https://publication.pravo.gov.ru/demo/gk-14",
                        "quote": "Допускается самозащита гражданских прав. Способы самозащиты должны быть соразмерны нарушению и не выходить за пределы действий, необходимых для его пресечения.",
                    },
                    {
                        "ref": "Позиция Минстроя России / ПП РФ № 491 (п. 6)",
                        "doc_exists": True,
                        "unit_exists": True,
                        "edition_applicable": True,
                        "semantic_support": True,
                        "corporate_available": True,
                        "anchor_verified": True,
                        "source_url": "https://publication.pravo.gov.ru/demo/pp-491",
                        "quote": "В состав общего имущества включается внутридомовая система отопления, состоящая из стояков, обогревающих элементов, регулирующей и запорной арматуры...",
                    },
                ],
                ensure_ascii=False,
            ),
            "calc_defaults_json": json.dumps(
                {"principal": "320000.00", "days": 30, "annual_rate_pct": "21.00", "penalty_daily_pct": "0.10"}
            ),
        },
        {
            "case_id": "DEMO-102",
            "profile_id": "expert-civil-zhkh",
            "title": "ЖКХ: распределение сверхнормативных КР на СОИ без решения ОСС",
            "category": "Жилищное право (ЖКХ)",
            "raw_text": (
                "Управляющая организация начислила собственникам МКД плату за КР на СОИ (электроэнергия) "
                "исходя из показаний ОДПУ в объёме, превышающем норматив. Решение общего собрания собственников "
                "об оплате по фактическому ОДПУ не принималось. Правомерно ли ежемесячное выставление сверхнормативного объёма?"
            ),
            "sanitized_text": (
                "Управляющая организация начислила собственникам МКД плату за КР на СОИ (электроэнергия) "
                "исходя из показаний ОДПУ в объёме, превышающем норматив. Решение общего собрания собственников "
                "об оплате по фактическому ОДПУ не принималось. Правомерно ли ежемесячное выставление сверхнормативного объёма?"
            ),
            "pii_findings_json": "[]",
            "base_ai_answer": (
                "По общему правилу при наличии ОДПУ расчёт ведётся по фактическим показаниям прибора учёта, "
                "поэтому управляющая организация вправе распределять весь объём электроэнергии на СОИ между собственниками."
            ),
            "lawyer_answer": (
                "По общему правилу при наличии ОДПУ расчёт ведётся по фактическим показаниям прибора учёта, "
                "поэтому управляющая организация вправе распределять весь объём электроэнергии на СОИ между собственниками."
            ),
            "suggested_edit": (
                "При отсутствии решения ОСС о распределении сверхнормативного объёма КР на СОИ в течение расчётного периода "
                "ежемесячное начисление ограничено нормативом (ч. 9.2 ст. 156 ЖК РФ), а перерасчёт по итогам года "
                "проводится по правилам Постановления Правительства РФ от 03.02.2022 № 92."
            ),
            "references_json": json.dumps(
                [
                    {
                        "ref": "ч. 9.2 ст. 156 ЖК РФ",
                        "doc_exists": True,
                        "unit_exists": True,
                        "edition_applicable": True,
                        "semantic_support": True,
                        "corporate_available": True,
                        "anchor_verified": True,
                        "source_url": "https://publication.pravo.gov.ru/demo/jk-156",
                        "quote": "Размер расходов на оплату коммунальных ресурсов, потребляемых при использовании и содержании общего имущества...",
                    },
                    {
                        "ref": "Постановление Правительства РФ от 03.02.2022 № 92",
                        "doc_exists": True,
                        "unit_exists": True,
                        "edition_applicable": True,
                        "semantic_support": True,
                        "corporate_available": True,
                        "anchor_verified": True,
                        "source_url": "https://publication.pravo.gov.ru/demo/pp-92-2022",
                        "quote": "Порядок проведения перерасчёта размера расходов на оплату коммунальных ресурсов на СОИ...",
                    },
                ],
                ensure_ascii=False,
            ),
            "calc_defaults_json": json.dumps(
                {"principal": "100000.00", "days": 30, "annual_rate_pct": "21.00", "penalty_daily_pct": "0.05"}
            ),
        },
        {
            "case_id": "DEMO-201",
            "profile_id": "expert-procurement-44fz",
            "title": "44-ФЗ: обязанность заказчика списать неустойку по ПП РФ № 783",
            "category": "Госзакупки (44-ФЗ)",
            "raw_text": (
                "Поставщик по контракту № 000000 (44-ФЗ) исполнил обязательства в полном объёме, но с просрочкой. "
                "Начислена неустойка 3,2% от цены контракта. Вправе ли заказчик отказаться от списания неустойки?"
            ),
            "sanitized_text": (
                "Поставщик по контракту [КОНТРАКТ_СКРЫТ] (44-ФЗ) исполнил обязательства в полном объёме, но с просрочкой. "
                "Начислена неустойка 3,2% от цены контракта. Вправе ли заказчик отказаться от списания неустойки?"
            ),
            "pii_findings_json": json.dumps(
                [{"type": "CONTRACT_ID", "original": "№ 000000", "masked": "[КОНТРАКТ_СКРЫТ]"}],
                ensure_ascii=False,
            ),
            "base_ai_answer": (
                "Списание неустойки является правом, а не обязанностью заказчика, поэтому заказчик может удержать "
                "всю сумму неустойки при оплате контракта."
            ),
            "lawyer_answer": (
                "Списание неустойки является правом, а не обязанностью заказчика, поэтому заказчик может удержать "
                "всю сумму неустойки при оплате контракта."
            ),
            "suggested_edit": (
                "Списание начисленных неустоек по ПП РФ от 04.07.2018 № 783 при полном исполнении контракта является "
                "ОБЯЗАННОСТЬЮ заказчика, а не правом (при сумме до 5% цены контракта списывается 100% неустойки)."
            ),
            "references_json": json.dumps(
                [
                    {
                        "ref": "ПП РФ от 04.07.2018 № 783",
                        "doc_exists": True,
                        "unit_exists": True,
                        "edition_applicable": True,
                        "semantic_support": True,
                        "corporate_available": True,
                        "anchor_verified": True,
                        "source_url": "https://publication.pravo.gov.ru/demo/pp-783",
                        "quote": "Заказчик осуществляет списание начисленных и неуплаченных сумм неустоек...",
                    }
                ],
                ensure_ascii=False,
            ),
            "calc_defaults_json": json.dumps(
                {"principal": "2000000.00", "days": 20, "annual_rate_pct": "21.00", "penalty_daily_pct": "0.10"}
            ),
        },
    ]

    for c in cases:
        conn.execute(
            """
            INSERT INTO workplace_case (
                case_id, profile_id, title, category, raw_text, sanitized_text, pii_findings_json,
                base_ai_answer, lawyer_answer, suggested_edit, references_json, calc_defaults_json,
                status, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'in_progress', ?)
            """,
            (
                c["case_id"],
                c["profile_id"],
                c["title"],
                c["category"],
                c["raw_text"],
                c["sanitized_text"],
                c["pii_findings_json"],
                c["base_ai_answer"],
                c["lawyer_answer"],
                c["suggested_edit"],
                c["references_json"],
                c["calc_defaults_json"],
                now,
            ),
        )

    positions = [
        {
            "position_id": "POS-001",
            "profile_id": "expert-civil-zhkh",
            "title": "Перерасчёт КР на СОИ при отсутствии решения ОСС",
            "rule_text": (
                "Без решения ОСС об оплате по фактическому ОДПУ ежемесячное начисление КР на СОИ ограничено "
                "нормативом (ч. 9.2 ст. 156 ЖК РФ), а корректировка до фактического потребления возможна "
                "только в рамках годового перерасчёта по Постановлению Правительства РФ № 92."
            ),
            "legal_basis": "ч. 9.2 ст. 156 ЖК РФ; ПП РФ от 03.02.2022 № 92",
            "all_terms": ["сои", "одпу", "норматив"],
            "exclude_terms": ["нежилое помещение без ои"],
            "status": "confirmed",
            "valid_time": "2022-09-01",
            "recorded_time": "2026-01-15",
            "claim": "Ежемесячный платёж за КР на СОИ без решения ОСС ограничен нормативом.",
            "ground": "ч. 9.2 ст. 156 ЖК РФ; ПП РФ от 03.02.2022 № 92",
            "warrant": "Принцип предсказуемости и защиты слабой стороны (собственника МКД).",
            "rebuttal": "Не применяется при наличии прямого решения ОСС о ежемесячном расчёте по ОДПУ.",
        },
        {
            "position_id": "POS-002",
            "profile_id": "expert-civil-zhkh",
            "title": "Договор управления МКД: старая оговорка о публичности",
            "rule_text": (
                "Ранее в базовой практике договор управления МКД мог рассматриваться по аналогии с публичным "
                "договором (ст. 426 ГК РФ); при сдвиге к непубличной модели позиция требует обязательного пересмотра "
                "с учётом ст. 162 ЖК РФ и детерминированного расчёта финансовых последствий."
            ),
            "legal_basis": "ст. 162 ЖК РФ; ст. 426 ГК РФ; ст. 395 ГК РФ",
            "all_terms": ["мкд", "договор", "управлен", "публичн"],
            "exclude_terms": [],
            "status": "confirmed",
            "valid_time": "2024-03-10",
            "recorded_time": "2026-02-01",
            "claim": "Прежняя квалификация условий договора управления МКД опиралась на ст. 426 ГК РФ.",
            "ground": "ст. 162 ЖК РФ; ст. 426 ГК РФ",
            "warrant": "Единство условий управления для всех собственников конкретного МКД.",
            "rebuttal": "Требует пересмотра при подтверждении сдвига «публичный → непубличный».",
        },
        {
            "position_id": "POS-441",
            "profile_id": "expert-procurement-44fz",
            "title": "Обязательность списания неустойки до 5% цены контракта по ПП РФ № 783",
            "rule_text": (
                "При полном исполнении обязательств по контракту (за исключением расторжения) списание неустойки "
                "в размере до 5% от цены контракта является обязанностью заказчика (100% суммы), а при сумме от 5% до 20% "
                "— списывается 50% при уплате поставщиком второй половины."
            ),
            "legal_basis": "ПП РФ от 04.07.2018 № 783; ч. 42.1 ст. 112 44-ФЗ",
            "all_terms": ["44-фз", "неустойк", "списан", "783"],
            "exclude_terms": ["контракт расторгнут неисполнением"],
            "status": "confirmed",
            "valid_time": "2018-07-04",
            "recorded_time": "2026-01-10",
            "claim": "Списание неустойки до 5% цены контракта является обязанностью заказчика.",
            "ground": "ПП РФ от 04.07.2018 № 783; ч. 42.1 ст. 112 44-ФЗ",
            "warrant": "Принцип соразмерности ответственности и поддержки исполнения госконтрактов.",
            "rebuttal": "Не применяется при расторжении контракта ввиду неисполнения.",
        },
    ]

    for p in positions:
        conn.execute(
            """
            INSERT INTO position (
                position_id, profile_id, title, rule_text, legal_basis,
                all_terms_json, exclude_terms_json, status, temporal, version,
                source_channel, source_case_id, diff_summary, review_reason,
                valid_time, recorded_time, claim, ground, warrant, rebuttal,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'current', 1, 'baseline', NULL, NULL, NULL, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                p["position_id"],
                p["profile_id"],
                p["title"],
                p["rule_text"],
                p["legal_basis"],
                json.dumps(p["all_terms"], ensure_ascii=False),
                json.dumps(p["exclude_terms"], ensure_ascii=False),
                p["status"],
                p["valid_time"],
                p["recorded_time"],
                p["claim"],
                p["ground"],
                p["warrant"],
                p["rebuttal"],
                now,
                now,
            ),
        )

    shifts = [
        {
            "shift_id": "SHIFT-101",
            "profile_id": "expert-civil-zhkh",
            "case_id": "DEMO-101",
            "title": "Договор управления МКД: публичный → непубличный",
            "shift_kind": "norm_shift",
            "valid_time": "2026-06-15",
            "recorded_time": "2026-05-02",
            "claim": "Договор управления МКД не является публичным в смысле ст. 426 ГК РФ.",
            "ground": "ст. 162 ЖК РФ; ст. 426 ГК РФ; ст. 9 ГК РФ; практика ВС РФ",
            "warrant": "Добросовестность и автономия воли сторон (ст. 9 ГК РФ): условия утверждает ОСС конкретного дома.",
            "rebuttal": "УО не вправе отказывать собственнику, уже подчиняющемуся действующему решению ОСС.",
            "diagnostic_questions": [
                "Принято ли действующее решение ОСС об утверждении условий договора управления?",
                "Кто выступает стороной спора: новый собственник, УО или группа жильцов?",
                "Есть ли признаки злоупотребления правом при изменении прежней оферты?",
            ],
            "interrupt_decision": "ask_lawyer",
            "affected_nodes_count": 2,
            "linked_position_ids": ["POS-001", "POS-002"],
            "status": "open",
            "summary": "Эксперт зафиксировал сдвиг (02.05.2026) раньше внешнего разъяснения/акта (15.06.2026). Затронуты 2 связанные позиции.",
        },
        {
            "shift_id": "SHIFT-103",
            "profile_id": "expert-civil-zhkh",
            "case_id": "DEMO-103",
            "title": "Радиатор без запорных кранов: «шов нормы»",
            "shift_kind": "method_seam",
            "valid_time": "2006-08-13",
            "recorded_time": "2026-05-18",
            "claim": "Без первого отключающего устройства квалификация радиатора зависит от фактического интереса клиента и доказательств замены.",
            "ground": "ст. 14 ГК РФ; п. 6 ПП РФ № 491; акты Минстроя России",
            "warrant": "Добросовестность и соразмерность защиты прав (ст. 14 ГК РФ): формальная норма не даёт однозначного ответа.",
            "rebuttal": "Если установлена самовольная замена прибора без согласования, риск сдвигается на собственника.",
            "diagnostic_questions": [
                "Чей интерес мы защищаем: собственника квартиры или управляющей организации?",
                "Имелось ли первое отключающее устройство на момент ввода дома и был ли акт осмотра?",
                "Подтверждается ли самовольная замена радиатора без проекта?",
            ],
            "interrupt_decision": "ask_lawyer",
            "affected_nodes_count": 1,
            "linked_position_ids": ["POS-001"],
            "status": "open",
            "summary": "Внешняя норма не менялась (valid_time стабильно), но зафиксирован сдвиг на уровне метода и диагностических вопросов.",
        },
    ]

    for s in shifts:
        conn.execute(
            """
            INSERT INTO shift_object (
                shift_id, profile_id, case_id, title, shift_kind, valid_time, recorded_time,
                claim, ground, warrant, rebuttal, diagnostic_questions_json,
                interrupt_decision, affected_nodes_count, linked_position_ids_json,
                status, summary, interview_answer, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
            """,
            (
                s["shift_id"],
                s["profile_id"],
                s["case_id"],
                s["title"],
                s["shift_kind"],
                s["valid_time"],
                s["recorded_time"],
                s["claim"],
                s["ground"],
                s["warrant"],
                s["rebuttal"],
                json.dumps(s["diagnostic_questions"], ensure_ascii=False),
                s["interrupt_decision"],
                s["affected_nodes_count"],
                json.dumps(s["linked_position_ids"], ensure_ascii=False),
                s["status"],
                s["summary"],
                now,
                now,
            ),
        )

    from .domain import build_skill_markdown

    for prof_id, prof_title, _, _, _, _ in profiles:
        prof_pos = [
            {
                "position_id": p["position_id"],
                "title": p["title"],
                "rule_text": p["rule_text"],
                "legal_basis": p["legal_basis"],
                "all_terms": p["all_terms"],
                "exclude_terms": p["exclude_terms"],
            }
            for p in positions
            if p["profile_id"] == prof_id
        ]
        md_v1, tokens_v1 = build_skill_markdown(prof_title, "v1.0", prof_pos)
        conn.execute(
            """
            INSERT INTO skill_release (profile_id, version, position_count, token_estimate, skill_markdown, changelog, created_at)
            VALUES (?, 'v1.0', ?, ?, ?, 'Базовый релиз экспертного профиля', ?)
            """,
            (prof_id, len(prof_pos), tokens_v1, md_v1, now),
        )
        conn.execute(
            """
            INSERT INTO audit_event (entity_type, entity_id, action, payload_json, created_at)
            VALUES ('profile', ?, 'initialized', '{"version":"v1.0"}', ?)
            """,
            (prof_id, now),
        )
