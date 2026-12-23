# Отчёт о выполнении этапа 06 (`STAGE-06`)

**Проект:** GigaLegal Demo 2026 (Редакция 2.0 / Этап 06 из 08)  
**Дата:** 2026-12-22  
**Предыдущий коммит:** `dfbb88f` (`feat(stage-05): professional profile C16-C20, append-only history, 5 graphs, migration 006, UI hub, and tests`)  
**Резервная копия БД до миграции `007`:** `backups/demo.sqlite3.pre-stage06.bak` (игнорируется `.gitignore`)

---

## 1. Область этапа
Реализован отдельный контур формирования и публикации выходных продуктов (`G03`, `X01–X04`) и внешняя платформа:
- **Модель экспертного пакета (`expert_package`):** `package_id`, `author_label`, `version`, `product_kind` (`skill`, `prompt`, `expert_rule`, `assistant`, `teaching_tool`, `expert_package`, `rest_bundle`, `mcp_bundle`), `domain_scope`, `selected_position_ids`, `selected_principle_ids`, `selected_method_ids`, `conditions`, `limitations`, `provenance` (разрешённые ссылки), `permissions`, `status`, `checksum` (SHA-256), `approved_by`, `approved_at`, `published_at`, `parent_package_id`, `changelog`.
- **Жизненный цикл и проверки:** `draft → compiled → approved → published`. Компиляция блокируется, если есть неподтверждённые элементы (например, `PO-HYP-001`), устаревшие элементы, отсутствуют условия/ограничения или сработал фильтр ПДн/клиентских фактов (`scan_privacy_and_sanitize`). Утверждение собирателем (`collector`/`ai`/`bot`) отклоняется (`HTTP 403`).
- **Сравнение двух выпусков (`unified diff`):** `GET /api/v1/output/packages/diff?from_id=PKG-ZHKH-1.0&to_id=PKG-ZHKH-1.1` возвращает добавленные/удалённые элементы и реальный `unified diff`. Существующий компилятор скиллов (`POST /api/v1/skills/compile`) и `compute_release_diff` сохранены.
- **Строгая изоляция черновиков и клиентских данных:** внешний список `/api/v1/output/external/packages` возвращает только `status = 'published'`. Попытка запроса к черновику возвращает `HTTP 403` и фиксируется в `external_request_log`.
- **Внешняя платформа (синтетическое сравнение):** `вопрос → базовый ответ → применение пакета → уточнённый ответ → использованные элементы и версия (с разрешёнными ссылками) → журнал`. Присутствует явный дисклеймер, что сравнение синтетическое и не является доказательством эффективности.
- **Обратная связь:** `POST /api/v1/output/external/feedback` маскирует ПДн и маршрутизирует запись в `G01_READONLY_IN` (`external_feedback_submission`).
- **MCP Read-Only (`app/mcp_server.py`):** сохранены все 6 прежних инструментов (`ping`, `list_profiles`, `search_legal_positions`, `fetch_rule`, `fetch_shift`, `check_applicability`) и добавлены 4 Read-Only инструмента: `list_published_packages`, `fetch_published_principles`, `fetch_published_methods`, `list_package_versions`. Запросы к черновикам, архивам (`fetch_archive`) и интервью (`fetch_interview`) явно отклоняются с `access_denied`.
- **События в шину `domain_event`:** `package.compiled`, `package.published`, `external.request_completed`.

---

## 2. Внесённые изменения и файлы
- **Новые файлы:**
  - `app/output_service.py`
  - `app/output_seed.py`
  - `app/output_routes.py`
  - `app/static/output_v6.js`
  - `tests/test_stage06_output.py`
  - `reports/STAGE-06.md`
- **Обновлённые файлы:**
  - `app/migrations.py` (обратимая миграция `007_output_gateway` — 3 таблицы + `down_sql`)
  - `app/db.py` (вызов `seed_output_data(conn)`)
  - `app/event_bus.py` (регистрация обработчиков `package.compiled`, `package.published`, `external.request_completed`)
  - `app/mcp_server.py` (4 новых Read-Only инструмента + явные отказы для черновиков/архивов/интервью)
  - `app/server.py` (подключение `build_output_router`)
  - `app/static/index.html` (подключён `/static/output_v6.js?v=1`)
  - `tests/test_stage05_profile.py` (обновлена проверка отката миграции `006` при наличии `007`)
  - `docs/*` (регенерированы через `scripts/generate_stage01_docs.py`)

---

## 3. Миграции БД
- Применена миграция `007` (`output_gateway`, обратима через `rollback_to(conn, "006")`).
- Проверено на `data/demo.sqlite3`:
  - `migrations`: `['001', '002', '003', '004', '005', '006', '007']`
  - Seed: `expert_package: 3` (`PKG-ZHKH-1.0` published, `PKG-ZHKH-1.1` published, `PKG-ZHKH-DRAFT-01` draft с `PO-HYP-001`).

---

## 4. Команды и фактические результаты проверок

### Миграция и регенерация документации
```text
migrations: ['001', '002', '003', '004', '005', '006', '007']
expert_package: 3
Generated 7 Stage 01 documents in docs
```

### Автотесты (`.\RUN_TESTS.bat`)
```text
Ran 43 tests in 30.547s
OK
```
Все 43 теста (включая 6 новых тестов `test_stage06_output.py`) пройдены успешно:
- наличие всех обязательных полей пакета и блокировка компиляции черновика с неподтверждённой гипотезой `PO-HYP-001`;
- полный жизненный цикл `draft → compile → approve → publish`, блокировка ПДн, запрет утверждения собирателем (`403`) и события `package.compiled`/`package.published`;
- сравнение двух выпусков (`PKG-ZHKH-1.0` → `PKG-ZHKH-1.1`) с `unified diff`;
- внешний запрос с журналом `external_request_log`, событием `external.request_completed`, отказом `403` для черновика и санитизированной обратной связью в `G01_READONLY_IN`;
- фактические вызовы MCP Read-Only и явный отказ для черновика, `fetch_archive` и `fetch_interview`;
- обратимость миграции `007`.

### Проверка UI в браузере
Выполнена через браузерного субагента на `http://127.0.0.1:18892/`:
- Кнопка **`Выход v6`** открывает модальный кабинет `Stage 06: G03, X01–X04` без ошибок консоли JS.
- Проверены все 5 вкладок:
  1. **«Обзор и продукты»** — KPI (`3` всего, `2` опубликовано, `1` черновик скрыт) и таблица границ изоляции.
  2. **«Пакеты и релизы (G03)»** — отображены `PKG-ZHKH-1.0`, `PKG-ZHKH-1.1`, `PKG-ZHKH-DRAFT-01`.
  3. **«Сравнение выпусков (diff)»** — `unified diff` `v1.0 → v1.1` с добавленными `PO-POS-RAD`, `PO-PRIN-GOODFAITH`, `PO-METH-SEAM`.
  4. **«Внешняя платформа»** — выполнен запрос на `PKG-ZHKH-1.1` (`EXT-F8C1BA94FB`), показаны базовый ответ, уточнённый ответ и 8 использованных элементов с разрешёнными ссылками.
  5. **«REST / MCP и журнал»** — проверены `list_published_packages` (`drafts_exposed: false`), `fetch_archive (отказ)` (`access_denied`) и таблица `external_request_log`.

---

## 5. Реализованные и замоканные механизмы
- **Реально работает:** 3 таблицы SQLite WAL (`expert_package`, `external_request_log`, `external_feedback_submission`), проверки подтверждения/актуальности/условий/ПДн, SHA-256 `checksum`, `unified diff`, публикация только после утверждения автором, строгий отказ `403` для черновиков, MCP Read-Only с отказами для архива/интервью, события `package.compiled`, `package.published`, `external.request_completed`, обратная связь через `G01_READONLY_IN`, UI-кабинет `Выход v6`.
- **Симулируется (`mock`):** синтетический генератор сравнения «базовый vs уточнённый ответ» (без внешнего вызова LLM).

---

## 6. Незакрытые дефекты и зависимости следующего этапа
- Косметическая мелочь в UI: при нажатии «Выполнить запрос» на вкладке «Внешняя платформа» зафиксирован один отменённый дублирующий `GET /api/v1/output/packages` при перерисовке (`status: 0`), функционально на работу не влияет.
- Следующий этап (07) может опираться на готовые пакеты `expert_package`, журнал `external_request_log`, обратную связь `external_feedback_submission` и MCP/REST-контракты этапа 06.

---

## 7. Статус этапа
Этап **06 из 08** завершён. Переход к этапу 07 не выполнялся.
