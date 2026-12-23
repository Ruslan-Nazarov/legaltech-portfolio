# Отчёт о выполнении этапа 01 (`STAGE-01`)

**Проект:** GigaLegal Demo 2026 (Редакция 2.0 / Этап 01 из 08)  
**Дата:** 2026-12-22  
**Исходная контрольная точка Git:** `f61c34d` (`chore: baseline checkpoint before stage-01 architecture`)  
**Резервная копия БД до миграций:** `backups/demo.sqlite3.pre-stage01.bak` (игнорируется `.gitignore`)

---

## 1. Фактическая инвентаризация исходного стенда и повторного использования

### Подтверждено фактически в `GigaLegal_Demo_2026`
- **Среда выполнения:** Python `3.12.14` (`..\zhkh_AI\.venv\Scripts\python.exe`), FastAPI `0.165.0`, Pydantic `2.14.4`, SQLite `3.53.1`.
- **SQLite:** режим `journal_mode = wal`, внешние ключи `PRAGMA foreign_keys = ON`.
- **Существующие таблицы:** `profile` (2), `workplace_case` (4), `position` (3), `shift_object` (2), `position_event` (1), `skill_release` (2), `audit_event` (2), `api_usage_log` (0).
- **Механизмы:** REST `/api/v1/*` с проверкой `X-API-Key` (HTTP 401), MCP JSON-RPC 2.0 (`app/mcp_server.py`), spotlight-гид (`app/static/app.js`), `snowballstemmer` (RU), `Decimal`-калькулятор, `python-docx`, `difflib`.

### Карта повторного использования (Read-Only обзор соседних проектов)
- `zhkh_AI/src/legal_workplace/` — кабинет, калькуляторы, мастерская, интервью, экспорты (кандидаты на этапы 02+, без клиентских данных).
- `zhkh_AI/src/legal_chat/` — пространство скиллов и профильный workflow.
- `zhkh_AI/src/lawyer_profile/` — применимость, вопросы, модель.
- `zhkh_AI/src/privacy/sanitizer.py` — фильтр ПДн для `G04`.
- `Interview/` — скиллы `S01–S16`, промпты и JSON-схемы для `W20`/`C15`.
- `macros_Word/`, `Praktika-MCP/` — справочные материалы для `W12` и `X02`.
- **Выявленный пробел:** отдельный переиспользуемый Python-пакет для графов в workspace отсутствует (используется клиентская визуализация).

### Выявленные пробелы в исходном репозитории (закрыты на этапе 01)
- Отсутствовал `.git` (инициализирован, создан базовый коммит `f61c34d` без секретов и БД).
- Отсутствовали версионируемые обратимые миграции (`init_db` удалял файл БД при несовпадении схемы).
- Отсутствовал единый реестр `W01–W26` / `C01–C20` / `G01–G04` / `X01–X04` / `T01–T02` и программно генерируемая карта.
- `position_event` не содержал полного конверта `EventEnvelope`, ключа идемпотентности и журнала доставки/ошибок.
- Отсутствовали документы `ARCHITECTURE`, `MODULE_REGISTRY`, `CONTRACTS`, `EVENTS`, `DATA_MODEL`, `MOCK_REGISTRY`, `SECURITY_BOUNDARIES`.

---

## 2. Внесённые изменения и файлы

### Новые модули Python
- `app/contracts.py` — типизированные контракты Pydantic v2: `DomainContour`, `LogicalArea`, `ImplementationStatus`, `ModuleEntry`, `MockRegistryEntry`, `EventEnvelope`, `HandlerResult`, `DispatchReceipt`, `DomainHandler` (единый интерфейс для mock и реальных алгоритмов), базовые DTO.
- `app/registry.py` — канонический реестр `MODULE_REGISTRY` (56 модулей: `W01–W26`, `C01–C20`, `G01–G04`, `X01–X04`, `T01–T02`), `MOCK_REGISTRY` (6 явных симуляций), функция `build_architecture_map()`.
- `app/event_bus.py` — локальный устойчивый диспетчер событий `EventBus` поверх SQLite WAL (`domain_event`, `event_dispatch_log`), идемпотентность по `idempotency_key`/`event_id`, фиксация ошибок и `retry_failed()`.
- `app/migrations.py` — обратимые SQLite-миграции (`001_baseline_schema`, `002_event_bus_and_governance`), таблица `schema_migrations` с checksum, `apply_migrations()` и `rollback_to()`.
- `scripts/generate_stage01_docs.py` — генератор документации этапа 01 из единого источника правды (`app/registry.py`, `app/migrations.py`).

### Обновлённые файлы
- `app/db.py` — `init_db()` переведён на `apply_migrations()`; `PRAGMA foreign_keys = ON` включается на каждом соединении.
- `app/server.py` — добавлено зеркалирование событий `_append_event()` в `domain_event` (с сохранением `position_event`) и новые эндпоинты:
  - `GET /api/v1/architecture/registry` (фильтры `contour`, `area`, `status`)
  - `GET /api/v1/architecture/registry/{module_id}`
  - `GET /api/v1/architecture/map`
  - `GET /api/v1/architecture/mocks`
  - `GET /api/v1/architecture/migrations`
  - `GET /api/v1/architecture/security`
  - `GET /api/v1/domain-events`
  - `POST /api/v1/domain-events/publish`
- `app/static/app.js` — на экране «Архитектурная карта» добавлены вкладки **«Реестр модулей (56)»** с фильтром **«Ещё не реализовано»** и **«Симуляции и миграции»**.
- `app/static/index.html` — обновлён параметр кеширования скрипта `app.js?v=5`.
- `.gitignore` — исключены `__pycache__`, `data/*.sqlite3*`, `backups/`, `.env`, ключи и логи.

### Документация (сгенерирована)
- `docs/ARCHITECTURE.md`
- `docs/MODULE_REGISTRY.md`
- `docs/CONTRACTS.md`
- `docs/EVENTS.md`
- `docs/DATA_MODEL.md`
- `docs/MOCK_REGISTRY.md`
- `docs/SECURITY_BOUNDARIES.md`

### Тесты
- `tests/test_stage01_architecture.py` — 6 новых тестов (полнота реестра и карты, устойчивость и идемпотентность цепочки событий, обработка ошибки и повтор `retry_failed`, запись прогона в `domain_event`, обратимый откат и повторное применение миграций + WAL/FK, границы безопасности).

---

## 3. Миграции БД
- Применены к существующей `data/demo.sqlite3` без потери данных:
  - `001` (`baseline_schema`, checksum `8a8d87aa28bb53a1`)
  - `002` (`event_bus_and_governance`, checksum `abcd58cd16c1b984`, обратимая через `rollback_to(conn, "001")`)
- Состояние после миграции: `journal_mode = wal`, `foreign_keys = 1`, `profile: 2`, `workplace_case: 4`, `position: 3`, `shift_object: 2`, `position_event: 1`, `domain_event: 0`.

---

## 4. Команды и фактические результаты проверок

### Автотесты (`.\RUN_TESTS.bat`)
```text
Ran 12 tests in 1.710s
OK
```
Все 6 исходных тестов (`tests/test_demo.py`) и все 6 новых тестов (`tests/test_stage01_architecture.py`) пройдены успешно.

### Проверка UI в браузере
- Временный сервер этапа 01 запущен на `http://127.0.0.1:18891/` (порт `18890` был занят ранее запущенным процессом, который не затрагивался).
- Главная оболочка загрузилась без консольных и сетевых ошибок (`HTTP 200`).
- **Карта контуров:** отображаются 6 контуров (`W01–W26`, `G01/G04`, `C01–C20`, `C19–C20`, `G03`, `X01–X04`), отмечены `G02 / C14` и `T01 / T02`.
- **Реестр модулей (56):** загружен из `/api/v1/architecture/map`; фильтр **«Ещё не реализовано»** корректно отображает 15 запланированных модулей (`W04, W11, W15, W17, W22, W24, W25, W26, C03, C04, C08, C10, C12, C17, C18`).
- **Симуляции и миграции:** отображаются `journal_mode: wal`, `foreign_keys: ON`, `synthetic_only: true`, миграции `001` и `002`, а также 6 записей `MOCK_REGISTRY`.
- После проверки временный сервер на `18891` остановлен.

---

## 5. Реализованные и замоканные механизмы
- **Реально работает:** реестр `MODULE_REGISTRY` и генератор карты, `EventBus` с SQLite-журналом и идемпотентностью, обратимые миграции `001`/`002`, `Decimal`-калькулятор, `snowballstemmer` (RU), компиляция `SKILL.md` и `diff`, экспорт `.docx`, REST `X-API-Key`, MCP JSON-RPC 2.0 (read-only), UI-вкладки реестра и миграций.
- **Симулируется (`mock` / `partial`, раскрыто в `docs/MOCK_REGISTRY.md`):** ответы LLM «До/После» (`X04`), авто-детектор расхождений (`C11`), верификатор ссылок НПА (`W05`), источник изменений НПА (`W08`), фоновый наблюдатель (`C02`), live-фильтр ПДн (`G04` — в seed обезличено заранее).
- **Ещё не реализовано (`planned`, 15 модулей):** `W04, W11, W15, W17, W22, W24, W25, W26, C03, C04, C08, C10, C12, C17, C18`.

---

## 6. Незакрытые дефекты и зависимости следующего этапа
- Порт `18890` занят ранее запущенным процессом старой версии сервера — для просмотра нового UI на `18890` пользователю нужно перезапустить `START_DEMO.bat`.
- Экраны `REF` в `app/static/app.js` (новости, фактчекинг, материалы, обсуждения, парсер, правовая база) пока используют статические клиентские массивы; перенос в SQLite — задача следующих этапов.
- Не подключён живой санитайзер `zhkh_AI/src/privacy/sanitizer.py` к `G04`.
- Двусторонний серверный канал для `G02 / C14` (чат Собирателя) пока только UI-уровня.
- Выделенный backend-движок графов (`W10` / `C17`) отсутствует.

---

## 7. Статус этапа
Этап **01 из 08** завершён. Переход к этапу 02 не выполнялся (требуется отдельное поручение).
