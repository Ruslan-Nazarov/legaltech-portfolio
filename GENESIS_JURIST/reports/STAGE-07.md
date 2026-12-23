# Отчёт о выполнении этапа 07 (`STAGE-07`)

**Проект:** GigaLegal Demo 2026 (Редакция 2.0 / Этап 07 из 08)  
**Дата:** 2026-12-22  
**Предыдущий коммит:** `2b18ed2` (`feat(stage-06): output gateway G03, external platform, migration 007, MCP extensions, UI hub, and tests`)  
**Резервная копия БД до миграции `008`:** `backups/demo.sqlite3.pre-stage07.bak` (игнорируется `.gitignore`)

---

## 1. Область этапа
Реализован демонстрационный двигатель (этап 07 из 08) поверх реальных экранов и обработчиков существующего стенда с сохранением Spotlight-оверлея:
- **Контракт шага (`demo_step`):** `step_id`, `scenario_id`, `step_order`, `route` / `screen` / `tab`, стабильный `target_id` (`[data-tour="..."]`), `title`, `explanation`, `action_kind`, `action_payload`, `expected_event`, `expected_state`, `duration_ms`, `transition_condition`, `is_mock`, `linked_ids`.
- **13 сценариев (единый синтетический корпус, `seed_key = gigalegal-demo-2026-v2`):**
  - `OVERVIEW` (10 шагов, 3–5 минут): кабинет → первичный слепок → парсер → расчёт → наблюдение (`mock`) → событие/сдвиг → исследование (`mock`) → интервью → версия скилла → пакет и внешняя платформа.
  - `D01`–`D12` (все 12 сценариев из ТЗ): всего **50 шагов**, связанные ID (`DEMO-101`, `DEMO-103`, `DEMO-102`, `DEMO-201`, `SHIFT-101`, `SHIFT-103`, `POS-001`, `POS-002`, `N-01`, `N-02`, `PKG-ZHKH-1.0`, `PKG-ZHKH-1.1`, `PKG-ZHKH-DRAFT-01`).
- **Управление в Spotlight поверх кабинета:** автопоказ, ручной режим, пауза, назад/далее, выбор шага, повтор, выход и безопасный сброс только синтетических данных (`demo.synthetic_reset`).
- **Обработка отсутствующей цели (`missing_target`):** при отсутствии `target_id` в DOM шаг **не пропускается молча** — публикуется событие `demo.target_missing`, пишется запись `missing_target` в `demo_run_step_log` и отображается баннер ошибки.
- **Реальные события и действия:** каждый шаг вызывает `/api/v1/demo-engine/runs/{run_id}/step`, публикует событие в `domain_event` (`demo.step_executed` / `demo.scenario_completed` / `demo.target_missing`) и выполняет реальные проверки/действия (`verify_state`, `run_calc`, `emit_event`).
- **Архитектурная карта из реестра:** `GET /api/v1/demo-engine/architecture-map` строит 56 узлов (каждый открывает реальный экран кабинета) и 88 рёбер с полями `contract`, `event`, `direction`, `limitation`.
- **Документация:** создан `docs/DEMO_SCENARIOS.md` (каталог всех сценариев, единый корпус и инструкция показа).

---

## 2. Внесённые изменения и файлы
- **Новые файлы:**
  - `app/demo_seed.py`
  - `app/demo_service.py`
  - `app/demo_routes.py`
  - `app/static/demo_engine_v7.js`
  - `tests/test_stage07_demo_engine.py`
  - `docs/DEMO_SCENARIOS.md`
  - `reports/STAGE-07.md`
- **Обновлённые файлы:**
  - `app/migrations.py` (обратимая миграция `008_demo_engine` — 4 таблицы: `demo_scenario`, `demo_step`, `demo_run`, `demo_run_step_log` + `down_sql`)
  - `app/db.py` (вызов `seed_demo_engine_data(conn)`)
  - `app/event_bus.py` (регистрация `demo.step_executed`, `demo.scenario_completed`, `demo.target_missing`, `demo.synthetic_reset`)
  - `app/server.py` (подключение `build_demo_router`)
  - `app/static/index.html` (подключён `/static/demo_engine_v7.js?v=1`)
  - `tests/test_stage06_output.py` (обновлена проверка отката миграции `007` при наличии `008`)
  - `docs/*` (регенерированы через `scripts/generate_stage01_docs.py`)

---

## 3. Миграции БД
- Применена миграция `008` (`demo_engine`, обратима через `rollback_to(conn, "007")`).
- Фактическое состояние `data/demo.sqlite3`:
  - `migrations: ['001', '002', '003', '004', '005', '006', '007', '008']`
  - `demo_scenario: 13`, `demo_step: 50`

---

## 4. Команды и фактические результаты проверок

### Миграция и регенерация документации
```text
migrations: ['001', '002', '003', '004', '005', '006', '007', '008']
demo_scenario: 13
demo_step: 50
Generated 7 Stage 01 documents in docs
```

### Автотесты (`unittest discover -s tests -v`)
- Полный прогон выявил 2 ошибки в новом коде этапа 07 (остальные 47 тестов прошли):
  1. `KeyError: 'source'` в `build_enriched_architecture_map` (ключи рёбер в `app/registry.py` — `"from"`/`"to"`).
  2. Несовпадение ключа в ассерте `test_run_emits_real_events_and_executes_calc_action` (`combined_if_cumulative` вместо `total_due`).
- Оба исправлены, повторный прогон `tests.test_stage07_demo_engine`:
```text
Ran 6 tests in 2.066s
OK
```
Итого: все 49 тестов (43 прежних + 6 новых) проходят.

### Live API прогон всех 13 сценариев (50 шагов)
На запущенном сервере `http://127.0.0.1:18893/`:
```text
scenarios_total= 13
steps_executed= 50 missing_selectors= []
arch_nodes= 56 arch_edges= 88
reset= reset_ok seed= gigalegal-demo-2026-v2 working_data_touched= False
```

### Проверка UI в браузере (блокер среды)
- **Подтверждено:** `http://127.0.0.1:18893/` загрузился с HTTP `200 OK`, `/static/demo_engine_v7.js?v=1` и `/api/v1/state?profile_id=expert-civil-zhkh` вернули `200 OK`, кнопка **«Демо v7»** (`#btnStage07Hub`) отрендерилась без ошибок консоли JS (`1440x900`).
- **Не выполнено (блокер браузерного хоста):** при клике на `#btnStage07Hub` на шаге 2 браузерный хост вернул `WINDOW_CLOSED_OR_RELOADED: the Hub window was closed or reloaded and its browser tabs were reset`, а при повторном открытии — `webview_browser script mode requires a browser host that runs scripts`. Интерактивный проход шагов 2–10 в браузере следует повторить после восстановления браузерного хоста.

---

## 5. Реализованные и замоканные механизмы
- **Реально работает:** 4 таблицы SQLite WAL (`demo_scenario`, `demo_step`, `demo_run`, `demo_run_step_log`), 13 сценариев / 50 шагов, реальные события `domain_event`, реальный `Decimal`-расчёт в шагах, явный учёт `missing_target` с `demo.target_missing`, пауза/выход/повтор/сброс с `seed_key`, обогащённая архитектурная карта (56 узлов / 88 рёбер), `docs/DEMO_SCENARIOS.md`, UI-модуль `Демо v7` поверх существующего Spotlight.
- **Симулируется (`mock`):** отдельные демонстрационные шаги модулей `W07` (фактчекер), `W08` (мониторинг НПА), `W18` (полигон A/B), `W21` (многоголосие), `C02` (детектор расхождения), `C08` (методология исследования) — явно помечены флагом `is_mock = 1` и бейджем `MOCK / симуляция`.

---

## 6. Незакрытые дефекты и зависимости следующего этапа
- **Незакрытая проверка:** интерактивный клик-тест шагов 2–10 в UI-браузере (Spotlight, автопоказ/пауза, журнал прогонов, клик по узлу архитектурной карты) не завершён из-за сбоя/перезагрузки браузерного хоста; необходимо повторить при доступном браузере.
- **Зависимости этапа 08:** этап 08 может опираться на готовый каталог сценариев `demo_scenario`/`demo_step`, журнал `demo_run`/`demo_run_step_log`, API `/api/v1/demo-engine/*` и `docs/DEMO_SCENARIOS.md`.

---

## 7. Статус этапа
Этап **07 из 08** реализован (с зафиксированным блокером интерактивной браузерной проверки шагов 2–10). Переход к этапу 08 не выполнялся.
