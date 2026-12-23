# Отчёт о выполнении этапа 02 (`STAGE-02`)

**Проект:** GigaLegal Demo 2026 (Редакция 2.0 / Этап 02 из 08)  
**Дата:** 2026-12-22  
**Предыдущий коммит:** `3e0a60a` (`feat(stage-01): inventory, module registry, contracts, durable event bus, migrations, and docs`)  
**Резервная копия БД до миграции `003`:** `backups/demo.sqlite3.pre-stage02.bak` (игнорируется `.gitignore`)

---

## 1. Область этапа и сверка старого каталога
Реализованы backend/API/UI-механизмы для **W01–W15, W24–W26** с опорой на принятый этап 01 (`EventBus`, `schema_migrations`, `MODULE_REGISTRY`).
- Проверен старый каталог калькуляторов `zhkh_AI/src/legal_workplace/calculate.py` (`deadline`, `interest`, `allocation`, `tariff`, `banded_fee`).
- Авторская мастерская (`W14`) оставлена на базовом CRUD/API-уровне для углубления на этапе 03.
- Корпус НПА и справочники строго синтетические (`synthetic_flag=1`).

---

## 2. Внесённые изменения и файлы

### Новые файлы
- `app/workplace_seed.py` — идемпотентный синтетический seed для таблиц этапа 02 (`legal_document`, `news_article`, `graph_node`, `graph_edge`, `workspace_document`, `workspace_finding`, `reference_directory`).
- `app/workplace_service.py` — доменная логика `W01–W15, W24–W26` с записью в SQLite и публикацией событий в `domain_event` (`case.parsed`, `case.edited`, `case.feedback_recorded`, `tool.executed`, `news.discovered`, `factcheck.completed`, `research.created`, `law.changed`, `document.created`, `document.updated`, `document.finding_recorded`).
- `app/workplace_routes.py` — FastAPI `APIRouter` (`/api/v1/*`) для всех модулей этапа 02.
- `app/static/workplace_v2.js` — интерактивная панель **«Кабинет v2»** с сохранением черновика парсера в `localStorage` и живыми вызовами всех API этапа 02.
- `tests/test_stage02_workplace.py` — 8 новых приёмочных тестов.

### Обновлённые файлы
- `app/migrations.py` — добавлена обратимая миграция `003_workplace_modules` (16 новых таблиц + `MIGRATION_003_DOWN`).
- `app/db.py` — подключение `seed_workplace_data(conn)` в `init_db()` (идемпотентно).
- `app/server.py` — подключён `build_workplace_router(db_path, event_bus)`.
- `app/registry.py` — обновлены статусы `W02–W04`, `W06–W07`, `W11`, `W15`, `W24–W26`, расширен `MOCK_REGISTRY` (`MOCK-07`, `MOCK-08`).
- `app/static/index.html` — подключён `workplace_v2.js?v=1`.
- `docs/*` — перегенерированы из `app/registry.py` и `app/migrations.py`.
- `tests/test_stage01_architecture.py` — проверка миграций адаптирована к наличию `003` (`assertTrue({"001", "002"}.issubset(...))`).

---

## 3. Миграции БД
- Применена миграция `003` (`workplace_modules`, обратима через `rollback_to(conn, "002")`).
- Проверено на существующей `data/demo.sqlite3`:
  - `migrations`: `['001', '002', '003']`
  - Сохранены данные этапа 01: `profile: 2`, `workplace_case: 4`, `position: 3`
  - Добавлены синтетические данные этапа 02: `legal_document: 7`, `news_article: 3`, `graph_node: 15`, `graph_edge: 9`, `workspace_document: 3`, `reference_directory: 4`

---

## 4. Команды и фактические результаты проверок

### Автотесты (`.\RUN_TESTS.bat`)
```text
Ran 20 tests in 6.688s
OK
```
Покрыты сквозные цепочки:
- `test_end_to_end_consultation_flow` (парсер → расчёт → верификатор → версия ответа → обратная связь)
- `test_news_factcheck_research_chain` (дедупликация `content_hash` → фактчек `mode=mock` → исследователь)
- `test_law_change_creates_research_task` (изменение НПА → автоматическая задача исследования)
- `test_legal_base_and_edition_diff` (поиск по синтетическому корпусу и `difflib.unified_diff`)
- `test_graphs_all_five_types_and_source_filter` (5 типов графов + фильтр по источнику)
- `test_calculators_and_buffer` (7 калькуляторов + буфер с `diff` + справочники)
- `test_documents_and_findings_versioning` (версионирование документов и находок)
- `test_migration_003_reversible` (откат `003` → `002` и повторное применение)

### Проверка UI в браузере (`http://127.0.0.1:18891/`)
- **0 консольных ошибок**, **0 сетевых ошибок** (все 34 запроса — `HTTP 200 OK`).
- **Парсер (`W02`):** `PRS-D67F2F` — отображены все 10 уровней, `mode=partial`.
- **База и Diff (`W03`/`W25`/`W26`):** 7 документов, unified diff по `DOC-JK-162` с `synthetic=true`.
- **Новости и Фактчек (`W06`/`W07`):** 3 новости, запуск фактчека по `NEWS-01` → статус `factchecked`, отчёт `FC-A00725` (`partially_inaccurate`, `mode=mock`).
- **Графы (`W10`):** отображены 9 связей по всем 5 типам (`historical`, `normative`, `relations`, `positions`, `contradictions`).
- **Буфер и Справочники (`W11`/`W24`):** `BUF-D598B4` (`перенос ст. 162 ЖК РФ` + unified diff), 4 строки в справочниках.
- После проверки временный сервер на `18891` остановлен.

---

## 5. Реализованные и замоканные механизмы
- **Реально работает:** SQLite-сохранение всех модулей `W01–W15, W24–W26`, версии ответов и документов, 10-уровневый разбор, поиск и `unified diff` редакций, дедупликация новостей (`content_hash`), 5 типов графов с фильтрацией, `Decimal`-калькулятор (`penalty_395`), календарные сроки, давность, кворум ОСС, нормализация буфера с `diff`, справочники, журнал событий `domain_event`.
- **Симулируется (`mock` / `partial`):** верификатор ссылок (`W05`), алгоритм вердикта фактчекера (`W07`, `MOCK-07`), процессуальный срок и модель перерасчёта КР на СОИ (`W09`, `MOCK-08`), упрощённый календарь рабочих дней (`deadline_working`, `partial`).

---

## 6. Незакрытые дефекты и зависимости следующего этапа
- Авторская мастерская (`W14`) пока представлена базовым CRUD `workspace_document` — подлежит углублению на этапе 03.
- Для отображения новых экранов на `18890` пользователю следует перезапустить `START_DEMO.bat`.
- Наблюдение webview-проверки: на очень первой загрузке перед рендером SPA клики мышью по отдельным кнопкам модального окна могли требовать `focus()` + `Enter`; стоит дополнительно проверить поведение на обычном Chrome/Edge.

---

## 7. Статус этапа
Этап **02 из 08** завершён. Переход к этапу 03 не выполнялся.
