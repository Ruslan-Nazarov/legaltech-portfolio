"""Исходные сценарии демонстрационного двигателя (Обзор + D01–D12).

Используется единый синтетический корпус:
- Консультации: DEMO-101 (договор управления МКД), DEMO-103 (радиатор без кранов), DEMO-102 (КР на СОИ), DEMO-201 (44-ФЗ)
- Изменения позиций: SHIFT-101, SHIFT-103
- Позиции: POS-001, POS-002, PO-PRIN-GOODFAITH
- Новости: N-01, N-02, N-03
- Экспертные пакеты: PKG-ZHKH-1.0, PKG-ZHKH-1.1, PKG-ZHKH-DRAFT-01
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from .db import utc_now

DEMO_SEED_KEY = "gigalegal-demo-2026-v2"


def _s(
    step_id: str,
    scenario_id: str,
    order: int,
    route: str,
    screen: str,
    target_id: str,
    title: str,
    explanation: str,
    expected_event: str,
    expected_state: str,
    *,
    tab: str | None = None,
    action_kind: str = "emit_event",
    action_payload: dict[str, Any] | None = None,
    duration_ms: int = 4000,
    transition_condition: str = "auto_timer",
    is_mock: bool = False,
    linked_ids: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "step_id": step_id,
        "scenario_id": scenario_id,
        "step_order": order,
        "route": route,
        "screen": screen,
        "tab": tab,
        "target_id": target_id,
        "title": title,
        "explanation": explanation,
        "action_kind": action_kind,
        "action_payload": action_payload or {},
        "expected_event": expected_event,
        "expected_state": expected_state,
        "duration_ms": duration_ms,
        "transition_condition": transition_condition,
        "is_mock": 1 if is_mock else 0,
        "linked_ids": linked_ids or [],
    }


def build_demo_scenarios() -> list[dict[str, Any]]:
    return [
        {
            "scenario_id": "OVERVIEW",
            "code": "ОБЗОР",
            "title": "Краткая экскурсия по концепции",
            "description": (
                "Последовательное раскрытие всей архитектуры «Генезис юриста»: от ежедневной работы юриста "
                "и становления профессионального знания до развития позиций, формализации метода и передачи опыта."
            ),
            "category": "overview",
            "duration_sec": 360,
            "is_mock": False,
            "linked_ids": ["DEMO-101", "DEMO-103", "SHIFT-101", "POS-001", "PKG-ZHKH-1.1"],
            "steps": [
                _s(
                    "OV-01", "OVERVIEW", 1, "#/consultations", "consultations",
                    '[data-tour="consult-main"]',
                    "1. Единая рабочая среда юриста",
                    "Профессиональное знание формируется прямо в ходе работы над делом: разбор договора управления МКД, редакция текста, ссылки на нормы и выгрузка документа Word происходят в одном окне без отдельных режимов.",
                    "demo.step_executed",
                    "Открыта консультация по договору управления МКД",
                    action_kind="verify_state",
                    action_payload={"check": "case_exists", "case_id": "DEMO-101"},
                    duration_ms=4500,
                    linked_ids=["DEMO-101"],
                ),
                _s(
                    "OV-02", "OVERVIEW", 2, "#/collector?tab=init", "collector",
                    '[data-tour="collector-main"]',
                    "2. Становление профессионального знания",
                    "Система не требует заранее описывать весь опыт в длинной анкете. Первичный образ профессионального мышления собирается постепенно из архива, публикаций и уточняющих бесед.",
                    "demo.step_executed",
                    "Подтверждено наличие первичного снимка профессионального опыта",
                    tab="init",
                    action_kind="verify_state",
                    action_payload={"check": "profile_snapshot_count"},
                    duration_ms=4500,
                    linked_ids=["POS-001", "POS-002"],
                ),
                _s(
                    "OV-03", "OVERVIEW", 3, "#/parser", "parser",
                    '[data-tour="parser-list"]',
                    "3. Как мыслит юрист: 10 уровней разбора",
                    "Перед выбором нормы юрист последовательно проходит от фактических обстоятельств и конфликта интересов к правоотношению, противоречиям и недостающим сведениям.",
                    "demo.step_executed",
                    "Показана многоуровневая структура анализа дела",
                    action_kind="emit_event",
                    action_payload={"stage": "parser", "case_id": "DEMO-101"},
                    duration_ms=4500,
                    linked_ids=["DEMO-101"],
                ),
                _s(
                    "OV-04", "OVERVIEW", 4, "#/tools", "tools",
                    '[data-tour="tools-det"]',
                    "4. Точные расчёты без языковой модели",
                    "Там, где требуется арифметическая точность, система выполняет расчёт неустойки и процентов напрямую — без вероятностной генерации текста и риска галлюцинаций.",
                    "demo.step_executed",
                    "Выполнен точный расчёт задолженности и неустойки",
                    action_kind="run_calc",
                    action_payload={"principal": "1500000.00", "days": 45, "annual_rate_pct": "21.00", "penalty_daily_pct": "0.10"},
                    duration_ms=4500,
                    linked_ids=["DEMO-101"],
                ),
                _s(
                    "OV-05", "OVERVIEW", 5, "#/collector?tab=overview", "collector",
                    '[data-tour="collector-main"]',
                    "5. Деликатное наблюдение Собирателя",
                    "Собиратель видит разрешённые действия юриста в режиме чтения, не вмешивается в текст и не переписывает черновик. Обнаружение расхождений показано как имитационный сценарий.",
                    "demo.step_executed",
                    "Зафиксировано наблюдение без изменения текста юриста",
                    tab="overview",
                    action_kind="emit_event",
                    action_payload={"stage": "observe", "source": "collector_observer_mock"},
                    duration_ms=4500,
                    is_mock=True,
                    linked_ids=["DEMO-101", "SHIFT-101"],
                ),
                _s(
                    "OV-06", "OVERVIEW", 6, "#/collector?tab=shift", "collector",
                    '[data-tour="collector-main"]',
                    "6. Развитие правовых позиций",
                    "Система различает две даты: когда появился внешний правовой акт и когда изменилось собственное понимание юриста. Старая позиция не стирается — фиксируется переход к новой.",
                    "demo.step_executed",
                    "Подтверждено изменение позиции по договору управления МКД",
                    tab="shift",
                    action_kind="verify_state",
                    action_payload={"check": "shift_exists", "shift_id": "SHIFT-101"},
                    duration_ms=5000,
                    linked_ids=["SHIFT-101", "POS-001", "POS-002"],
                ),
                _s(
                    "OV-07", "OVERVIEW", 7, "#/collector?tab=history", "collector",
                    '[data-tour="collector-main"]',
                    "7. Исследование причин и гипотезы",
                    "Прежде чем обновлять знания, Собиратель собирает противоречия и конкурирующие гипотезы о причинах изменения позиции. Механика автоподбора гипотез — имитационный сценарий.",
                    "demo.step_executed",
                    "Открыта история изменений и исследовательские гипотезы",
                    tab="history",
                    action_kind="verify_state",
                    action_payload={"check": "collector_research_count"},
                    duration_ms=4500,
                    is_mock=True,
                    linked_ids=["SHIFT-101", "SHIFT-103"],
                ),
                _s(
                    "OV-08", "OVERVIEW", 8, "#/discussions?tab=interview", "discussions",
                    '[data-tour="disc-main"]',
                    "8. Исследовательский диалог",
                    "В спорных делах, как с радиатором без запорных кранов, важно сначала уточнить факты и оговорки. Окончательный смысл формулирует человек в диалоге с Собирателем.",
                    "demo.step_executed",
                    "Открыта форма уточняющей беседы с юристом",
                    tab="interview",
                    action_kind="emit_event",
                    action_payload={"stage": "interview", "case_id": "DEMO-103"},
                    duration_ms=4500,
                    linked_ids=["DEMO-103", "SHIFT-103"],
                ),
                _s(
                    "OV-09", "OVERVIEW", 9, "#/skills?tab=diff", "skills",
                    '[data-tour="skills-main"]',
                    "9. Формализация профессионального метода",
                    "Подтверждённые позиции собираются в понятную профессиональную инструкцию. Юрист наглядно видит сравнение прежней и новой редакций перед утверждением.",
                    "demo.step_executed",
                    "Проверена актуальная редакция профессиональной инструкции",
                    tab="diff",
                    action_kind="verify_state",
                    action_payload={"check": "skill_release_count"},
                    duration_ms=4500,
                    linked_ids=["POS-001", "POS-002"],
                ),
                _s(
                    "OV-10", "OVERVIEW", 10, "#/platform?tab=api", "platform",
                    '[data-tour="platform-main"]',
                    "10. Передача профессионального опыта",
                    "Во внешние системы передаются только опубликованные экспертные пакеты по защищённому ключу доступа. Личные заметки и неподтверждённые черновики остаются закрытыми.",
                    "demo.step_executed",
                    "Подтверждена выдача только опубликованных экспертных пакетов",
                    tab="api",
                    action_kind="verify_state",
                    action_payload={"check": "published_packages"},
                    duration_ms=5000,
                    linked_ids=["PKG-ZHKH-1.1", "PKG-ZHKH-DRAFT-01"],
                ),
            ],
        },
        {
            "scenario_id": "D01",
            "code": "С01",
            "title": "Архив, интервью и первая версия опыта",
            "description": "Подключение разрешённого архива в режиме чтения, уточняющая беседа и сборка первой подтверждённой версии профессионального знания.",
            "category": "scenario",
            "duration_sec": 120,
            "is_mock": False,
            "linked_ids": ["POS-001", "POS-002", "DEMO-101"],
            "steps": [
                _s("D01-01", "D01", 1, "#/materials", "materials", '[data-tour="mat-main"]', "1. Архив материалов в режиме чтения", "Открыты публикации, разрешённые автором, тогда как личная заметка остаётся закрытой для Собирателя.", "demo.step_executed", "Показан архив материалов с разграничением доступа", linked_ids=["DEMO-101"]),
                _s("D01-02", "D01", 2, "#/collector?tab=gateway", "collector", '[data-tour="collector-main"]', "2. Защита исходных материалов", "Собиратель не имеет права изменять или удалять файлы юриста — действует строгий режим чтения.", "demo.step_executed", "Подтверждены ограничения на чтение источников", tab="gateway", action_kind="verify_state", action_payload={"check": "collector_sources_count"}, linked_ids=["DEMO-101"]),
                _s("D01-03", "D01", 3, "#/discussions?tab=interview", "discussions", '[data-tour="disc-main"]', "3. Уточняющая беседа с экспертом", "Недостающие основания и границы применимости выясняются до включения вывода в общий опыт.", "demo.step_executed", "Открыта беседа для уточнения авторской позиции", tab="interview", linked_ids=["POS-001"]),
                _s("D01-04", "D01", 4, "#/collector?tab=init", "collector", '[data-tour="collector-main"]', "4. Первая подтверждённая версия", "В основу профессионального образа входят только подтверждённые позиции без домыслов и неподтверждённых гипотез.", "demo.step_executed", "Подтверждён первичный снимок профессионального опыта", tab="init", action_kind="verify_state", action_payload={"check": "profile_snapshot_count"}, linked_ids=["POS-001", "POS-002"]),
            ],
        },
        {
            "scenario_id": "D02",
            "code": "С02",
            "title": "Консультация: разбор, база, черновик, расчёт и правка",
            "description": "Полный путь решения вопроса по договору управления МКД с правовой базой, точным расчётом и сохранением авторской правки.",
            "category": "scenario",
            "duration_sec": 180,
            "is_mock": False,
            "linked_ids": ["DEMO-101", "POS-002"],
            "steps": [
                _s("D02-01", "D02", 1, "#/consultations", "consultations", '[data-tour="consult-list"]', "1. Выбор правового вопроса", "Обращение по договору управления МКД: соотношение ст. 162 ЖК РФ и ст. 426 ГК РФ.", "demo.step_executed", "Выбран учебный кейс по договору управления МКД", action_kind="verify_state", action_payload={"check": "case_exists", "case_id": "DEMO-101"}, linked_ids=["DEMO-101"]),
                _s("D02-02", "D02", 2, "#/parser", "parser", '[data-tour="parser-list"]', "2. Многоуровневый разбор ситуации", "Выделение участников, конфликта интересов, коллизии норм и недостающих фактов.", "demo.step_executed", "Показан 10-уровневый разбор дела", linked_ids=["DEMO-101"]),
                _s("D02-03", "D02", 3, "#/legalbase", "legalbase", '#mainArea', "3. Проверка по правовой базе", "Обращение к текстам норм: ст. 162 ЖК РФ, ст. 426 ГК РФ, ст. 9 ГК РФ.", "demo.step_executed", "Открыта демонстрационная правовая база", linked_ids=["DEMO-101"]),
                _s("D02-04", "D02", 4, "#/consultations", "consultations", '[data-tour="consult-main"]', "4. Базовый черновик для сравнения", "Учебный черновик опирается на устаревшую трактовку о публичном договоре — его предстоит уточнить.", "demo.step_executed", "Показан исходный черновик (имитация ответа модели)", is_mock=True, linked_ids=["DEMO-101"]),
                _s("D02-05", "D02", 5, "#/tools", "tools", '[data-tour="tools-det"]', "5. Точный расчёт неустойки и процентов", "Арифметический расчёт по ст. 395 ГК РФ и договорной пене выполняется без языковой модели.", "demo.step_executed", "Расчёт выполнен вычислительным модулем", action_kind="run_calc", action_payload={"principal": "1500000.00", "days": 45, "annual_rate_pct": "21.00", "penalty_daily_pct": "0.10"}, linked_ids=["DEMO-101"]),
                _s("D02-06", "D02", 6, "#/consultations", "consultations", '[data-tour="context-panel"]', "6. Сверка ссылок и контекста", "Правая панель помогает удерживать связанные нормы и позиции, не теряя текст консультации.", "demo.step_executed", "Контекст дела и ссылки сверены", linked_ids=["DEMO-101", "POS-002"]),
            ],
        },
        {
            "scenario_id": "D03",
            "code": "С03",
            "title": "Новость, проверка утверждений и значимость",
            "description": "Разбор отраслевой новости ЖКХ, отделение точных выводов от упрощённых заголовков и оценка значимости для практики.",
            "category": "scenario",
            "duration_sec": 120,
            "is_mock": True,
            "linked_ids": ["N-01", "DEMO-101"],
            "steps": [
                _s("D03-01", "D03", 1, "#/news", "news", '[data-tour="news-list"]', "1. Отраслевая новость ЖКХ", "Обзор практики по разграничению ст. 162 ЖК РФ и ст. 426 ГК РФ.", "demo.step_executed", "Открыта публикация в ленте новостей", linked_ids=["N-01", "DEMO-101"]),
                _s("D03-02", "D03", 2, "#/factcheck", "factcheck", '[data-tour="fact-main"]', "2. Проверка отдельных утверждений", "Отделяем подтверждённые тезисы от неточных обобщений из открытых каналов.", "demo.step_executed", "Показан разбор утверждений (имитационный сценарий)", is_mock=True, linked_ids=["N-01"]),
                _s("D03-03", "D03", 3, "#/factcheck", "factcheck", '[data-tour="fact-main"]', "3. Оценка значимости для практики", "Фиксация противоречий и решение о передаче вопроса в дальнейшее исследование.", "demo.step_executed", "Оценка значимости зафиксирована", is_mock=True, linked_ids=["N-01", "DEMO-101"]),
            ],
        },
        {
            "scenario_id": "D04",
            "code": "С04",
            "title": "Изменение нормы, затронутые позиции и решение",
            "description": "Отслеживание проекта изменений ПП РФ № 92 и перевод зависимой позиции по КР на СОИ в статус пересмотра.",
            "category": "scenario",
            "duration_sec": 120,
            "is_mock": True,
            "linked_ids": ["POS-001", "DEMO-102", "N-02"],
            "steps": [
                _s("D04-01", "D04", 1, "#/monitoring", "monitoring", '[data-tour="mon-main"]', "1. Сигнал об изменении регулирования", "Учебный сигнал о проекте поправок к ПП РФ № 92 по перерасчёту КР на СОИ.", "demo.step_executed", "Открыт мониторинг правовых изменений", is_mock=True, linked_ids=["N-02", "DEMO-102"]),
                _s("D04-02", "D04", 2, "#/collector?tab=positions", "collector", '[data-tour="collector-main"]', "2. Поиск зависимых позиций", "Позиция по КР на СОИ связана с ч. 9.2 ст. 156 ЖК РФ и ПП РФ № 92, поэтому отмечается для проверки.", "demo.step_executed", "Найдена зависимая позиция в реестре", tab="positions", action_kind="verify_state", action_payload={"check": "position_exists", "position_id": "POS-001"}, linked_ids=["POS-001"]),
                _s("D04-03", "D04", 3, "#/monitoring", "monitoring", '[data-tour="mon-main"]', "3. Решение остаётся за юристом", "Система не переписывает позицию автоматически, а ставит её в очередь пересмотра для человека.", "demo.step_executed", "Показан контроль решения эксперта", linked_ids=["POS-001", "DEMO-102"]),
            ],
        },
        {
            "scenario_id": "D05",
            "code": "С05",
            "title": "Многоголосие, аргументы и подтверждение принципа",
            "description": "Обсуждение сложного сдвига с участием разных исследовательских ролей и утверждение общего принципа автором.",
            "category": "scenario",
            "duration_sec": 120,
            "is_mock": True,
            "linked_ids": ["DEMO-101", "SHIFT-101"],
            "steps": [
                _s("D05-01", "D05", 1, "#/discussions?tab=polyphony", "discussions", '[data-tour="polyphony-main"]', "1. Обсуждение в нескольких ролях", "Юрист, теоретик права, критик и Собиратель разбирают аргументы по договору управления МКД.", "demo.step_executed", "Открыто обсуждение (имитационный сценарий)", tab="polyphony", is_mock=True, linked_ids=["DEMO-101"]),
                _s("D05-02", "D05", 2, "#/discussions?tab=polyphony", "discussions", '[data-tour="polyphony-main"]', "2. Выделение принципа добросовестности", "Формулируется оговорка о недопустимости злоупотребления правом при изменении условий договора.", "demo.step_executed", "Принцип добросовестности сформулирован", tab="polyphony", linked_ids=["SHIFT-101"]),
                _s("D05-03", "D05", 3, "#/collector?tab=positions", "collector", '[data-tour="collector-main"]', "3. Подтверждение человеком", "Только юрист переводит сформулированный принцип в статус подтверждённой позиции.", "demo.step_executed", "Открыт список позиций для утверждения", tab="positions", linked_ids=["POS-001"]),
            ],
        },
        {
            "scenario_id": "D06",
            "code": "С06",
            "title": "Авторская статья, редакции и позиция",
            "description": "Работа в авторской мастерской, сохранение прежних редакций текста и связь статьи с позицией юриста.",
            "category": "scenario",
            "duration_sec": 120,
            "is_mock": False,
            "linked_ids": ["DEMO-101", "POS-001"],
            "steps": [
                _s("D06-01", "D06", 1, "#/materials", "materials", '[data-tour="mat-main"]', "1. Авторская статья в мастерской", "Публикация о договоре управления МКД с явным разрешением на анализ Собирателем.", "demo.step_executed", "Открыта статья в мастерской", linked_ids=["DEMO-101"]),
                _s("D06-02", "D06", 2, "#/materials", "materials", '[data-tour="mat-main"]', "2. Преемственность редакций", "Развитие аргументации сохраняется по шагам, без перезаписи исходного черновика.", "demo.step_executed", "Показана история редакций статьи", linked_ids=["DEMO-101"]),
                _s("D06-03", "D06", 3, "#/collector?tab=positions", "collector", '[data-tour="collector-main"]', "3. Связь текста с позицией", "Вывод из статьи сопоставляется с реестром позиций и ожидает подтверждения автора.", "demo.step_executed", "Проверена связка между статьёй и позицией", tab="positions", linked_ids=["POS-001"]),
            ],
        },
        {
            "scenario_id": "D07",
            "code": "С07",
            "title": "Инструкция, проверка, обратная связь и повтор",
            "description": "Полный цикл формализации метода: сборка профессиональной инструкции, сравнение редакций, испытательный прогон и учёт замечаний.",
            "category": "scenario",
            "duration_sec": 150,
            "is_mock": True,
            "linked_ids": ["POS-001", "POS-002", "DEMO-101"],
            "steps": [
                _s("D07-01", "D07", 1, "#/skills?tab=diff", "skills", '[data-tour="skills-main"]', "1. Сравнение редакций инструкции", "Реальная сборка профессиональной инструкции и наглядное выделение изменений.", "demo.step_executed", "Проверены выпуски профессиональной инструкции", tab="diff", action_kind="verify_state", action_payload={"check": "skill_release_count"}, linked_ids=["POS-001"]),
                _s("D07-02", "D07", 2, "#/skills?tab=test", "skills", '[data-tour="skills-main"]', "2. Сравнение «до» и «после»", "Учебное испытание показывает, как меняются ответы после подключения подтверждённых позиций.", "demo.step_executed", "Открыт стенд сравнения (имитационный сценарий)", tab="test", is_mock=True, linked_ids=["DEMO-101"]),
                _s("D07-03", "D07", 3, "#/discussions?tab=feedback", "discussions", '[data-tour="disc-main"]', "3. Обратная связь от практики", "Замечания эксперта и пользователей привязываются к конкретной редакции инструкции.", "demo.step_executed", "Открыт журнал обратной связи", tab="feedback", linked_ids=["DEMO-101"]),
                _s("D07-04", "D07", 4, "#/skills?tab=history", "skills", '[data-tour="skills-main"]', "4. Новая редакция и повторная проверка", "После уточнения выпускается следующая редакция и цикл проверки повторяется.", "demo.step_executed", "Показана история редакций инструкции", tab="history", linked_ids=["POS-001", "POS-002"]),
            ],
        },
        {
            "scenario_id": "D08",
            "code": "С08",
            "title": "Прежняя и новая позиция, история и интервью",
            "description": "Подробный разбор сдвига позиции по договору управления МКД и «шва нормы» в деле о радиаторе без запорных кранов.",
            "category": "scenario",
            "duration_sec": 150,
            "is_mock": False,
            "linked_ids": ["SHIFT-101", "SHIFT-103", "POS-001", "POS-002"],
            "steps": [
                _s("D08-01", "D08", 1, "#/collector?tab=shift", "collector", '[data-tour="collector-main"]', "1. Структура изменения позиции", "Сопоставление тезиса, основания, связующего правила и исключений до и после пересмотра.", "demo.step_executed", "Проверен объект изменения позиции", tab="shift", action_kind="verify_state", action_payload={"check": "shift_exists", "shift_id": "SHIFT-101"}, linked_ids=["SHIFT-101"]),
                _s("D08-02", "D08", 2, "#/collector?tab=history", "collector", '[data-tour="collector-main"]', "2. Две шкалы времени", "Разделение даты внешнего акта и момента, когда изменение было осознано самим юристом.", "demo.step_executed", "Показана двухвременная история мышления", tab="history", linked_ids=["SHIFT-101", "SHIFT-103"]),
                _s("D08-03", "D08", 3, "#/collector?tab=walkthrough", "collector", '[data-tour="collector-main"]', "3. Пошаговая фиксация изменений", "Пошаговый прогон сохраняет каждое событие в неизменяемый журнал истории.", "demo.step_executed", "Открыт пошаговый разбор сдвига", tab="walkthrough", linked_ids=["SHIFT-101"]),
                _s("D08-04", "D08", 4, "#/discussions?tab=interview", "discussions", '[data-tour="disc-main"]', "4. Диагностические вопросы до вывода", "Уточнение обстоятельств по радиатору без кранов до вынесения окончательной оценки.", "demo.step_executed", "Открыта форма диагностического интервью", tab="interview", linked_ids=["SHIFT-103"]),
            ],
        },
        {
            "scenario_id": "D09",
            "code": "С09",
            "title": "Точный калькулятор и вставка результата",
            "description": "Выполнение точного расчёта процентов и неустойки без языковой модели и перенос результата в текст консультации.",
            "category": "scenario",
            "duration_sec": 90,
            "is_mock": False,
            "linked_ids": ["DEMO-101", "DEMO-201"],
            "steps": [
                _s("D09-01", "D09", 1, "#/tools", "tools", '[data-tour="tools-det"]', "1. Вычисление точных сумм", "Серверный расчёт неустойки и процентов по ст. 395 ГК РФ с точностью до копейки.", "demo.step_executed", "Расчёт выполнен без языковой модели", action_kind="run_calc", action_payload={"principal": "320000.00", "days": 30, "annual_rate_pct": "21.00", "penalty_daily_pct": "0.10"}, linked_ids=["DEMO-103"]),
                _s("D09-02", "D09", 2, "#/tools", "tools", '[data-tour="tools-det"]', "2. Перенос в рабочий документ", "Готовый результат сохраняется в буфере инструментов для вставки в консультацию.", "demo.step_executed", "Буфер результатов готов к вставке", linked_ids=["DEMO-101"]),
            ],
        },
        {
            "scenario_id": "D10",
            "code": "С10",
            "title": "Правовой граф, узлы и источники",
            "description": "Исследование взаимосвязей между нормами, позициями, принципами и методами на пяти правовых графах.",
            "category": "scenario",
            "duration_sec": 120,
            "is_mock": False,
            "linked_ids": ["POS-001", "POS-002", "SHIFT-101"],
            "steps": [
                _s("D10-01", "D10", 1, "#/graphs", "graphs", '[data-tour="graphs-main"]', "1. Пять измерений правовых связей", "Карты источников, позиций, принципов, методов и исторического развития.", "demo.step_executed", "Открыт раздел правовых графов", linked_ids=["POS-001", "POS-002"]),
                _s("D10-02", "D10", 2, "#/graphs", "graphs", '[data-tour="graphs-main"]', "2. Прослеживаемость к источнику", "Каждый узел графа ведёт к конкретному основанию и зафиксированному изменению.", "demo.step_executed", "Проверены связи узлов с источниками", linked_ids=["SHIFT-101"]),
            ],
        },
        {
            "scenario_id": "D11",
            "code": "С11",
            "title": "Экспертный пакет, публикация и внешняя платформа",
            "description": "Передача только проверенного опыта во внешние сервисы с защитой черновиков и журналом обращений.",
            "category": "scenario",
            "duration_sec": 150,
            "is_mock": False,
            "linked_ids": ["PKG-ZHKH-1.0", "PKG-ZHKH-1.1", "PKG-ZHKH-DRAFT-01"],
            "steps": [
                _s("D11-01", "D11", 1, "#/platform", "platform", '[data-tour="platform-main"]', "1. Опубликованные пакеты знаний", "Наружу доступны только подтверждённые выпуски; черновик надёжно скрыт.", "demo.step_executed", "Подтверждён состав опубликованных пакетов", action_kind="verify_state", action_payload={"check": "published_packages"}, linked_ids=["PKG-ZHKH-1.0", "PKG-ZHKH-1.1"]),
                _s("D11-02", "D11", 2, "#/platform?tab=api", "platform", '[data-tour="platform-main"]', "2. Защищённый программный доступ", "Внешние системы обязаны предъявлять действительный ключ доступа.", "demo.step_executed", "Открыт раздел проверки внешнего доступа", tab="api", linked_ids=["PKG-ZHKH-1.1"]),
                _s("D11-03", "D11", 3, "#/platform?tab=logs", "platform", '[data-tour="platform-main"]', "3. Прозрачность всех обращений", "Каждое обращение и каждый отказ фиксируются в журнале контроля.", "demo.step_executed", "Открыт журнал внешних обращений", tab="logs", action_kind="verify_state", action_payload={"check": "external_logs_count"}, linked_ids=["PKG-ZHKH-1.1"]),
            ],
        },
        {
            "scenario_id": "D12",
            "code": "С12",
            "title": "Новый материал, уточнение и сохранение истории",
            "description": "Непрерывное взаимное развитие: появление нового материала уточняет позицию юриста и обогащает инструкции без потери истории.",
            "category": "scenario",
            "duration_sec": 150,
            "is_mock": False,
            "linked_ids": ["DEMO-103", "SHIFT-103", "PKG-ZHKH-1.1"],
            "steps": [
                _s("D12-01", "D12", 1, "#/materials", "materials", '[data-tour="mat-main"]', "1. Новый практический материал", "Глава практикума о радиаторе без запорных кранов дополняет рабочий опыт.", "demo.step_executed", "Открыт материал практикума", linked_ids=["DEMO-103"]),
                _s("D12-02", "D12", 2, "#/collector?tab=history", "collector", '[data-tour="collector-main"]', "2. Сохранение всей прежней логики", "Новая редакция опыта добавляется поверх старой, не стирая прежних аргументов.", "demo.step_executed", "Подтверждено сохранение истории версий", tab="history", action_kind="verify_state", action_payload={"check": "profile_versions_count"}, linked_ids=["SHIFT-103"]),
                _s("D12-03", "D12", 3, "#/architecture", "architecture", '[data-tour="arch-map"]', "3. Целостность всей системы", "Архитектурная карта связывает реальные разделы приложения в единый контур развития.", "demo.step_executed", "Открыта интерактивная архитектурная карта", linked_ids=["PKG-ZHKH-1.1"]),
            ],
        },
    ]


def seed_demo_engine_data(conn: sqlite3.Connection) -> None:
    """Idempotently seed OVERVIEW + D01–D12 scenarios and steps."""
    now = utc_now()
    scenarios = build_demo_scenarios()
    for sc in scenarios:
        steps = sc["steps"]
        conn.execute(
            """
            INSERT INTO demo_scenario (
                scenario_id, code, title, description, category, duration_sec,
                seed_key, is_mock, step_count, linked_ids_json, status, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ready', ?)
            ON CONFLICT(scenario_id) DO UPDATE SET
                code = excluded.code,
                title = excluded.title,
                description = excluded.description,
                category = excluded.category,
                duration_sec = excluded.duration_sec,
                seed_key = excluded.seed_key,
                is_mock = excluded.is_mock,
                step_count = excluded.step_count,
                linked_ids_json = excluded.linked_ids_json,
                updated_at = excluded.updated_at
            """,
            (
                sc["scenario_id"],
                sc["code"],
                sc["title"],
                sc["description"],
                sc["category"],
                sc["duration_sec"],
                DEMO_SEED_KEY,
                1 if sc["is_mock"] else 0,
                len(steps),
                json.dumps(sc["linked_ids"], ensure_ascii=False),
                now,
            ),
        )
        for st in steps:
            conn.execute(
                """
                INSERT INTO demo_step (
                    step_id, scenario_id, step_order, route, screen, tab, target_id,
                    title, explanation, action_kind, action_payload_json,
                    expected_event, expected_state, duration_ms, transition_condition,
                    is_mock, linked_ids_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(step_id) DO UPDATE SET
                    scenario_id = excluded.scenario_id,
                    step_order = excluded.step_order,
                    route = excluded.route,
                    screen = excluded.screen,
                    tab = excluded.tab,
                    target_id = excluded.target_id,
                    title = excluded.title,
                    explanation = excluded.explanation,
                    action_kind = excluded.action_kind,
                    action_payload_json = excluded.action_payload_json,
                    expected_event = excluded.expected_event,
                    expected_state = excluded.expected_state,
                    duration_ms = excluded.duration_ms,
                    transition_condition = excluded.transition_condition,
                    is_mock = excluded.is_mock,
                    linked_ids_json = excluded.linked_ids_json
                """,
                (
                    st["step_id"],
                    st["scenario_id"],
                    st["step_order"],
                    st["route"],
                    st["screen"],
                    st["tab"],
                    st["target_id"],
                    st["title"],
                    st["explanation"],
                    st["action_kind"],
                    json.dumps(st["action_payload"], ensure_ascii=False),
                    st["expected_event"],
                    st["expected_state"],
                    st["duration_ms"],
                    st["transition_condition"],
                    st["is_mock"],
                    json.dumps(st["linked_ids"], ensure_ascii=False),
                ),
            )
