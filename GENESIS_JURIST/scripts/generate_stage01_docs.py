"""Generate Stage 01 architecture documentation from the canonical Python registry."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.migrations import MIGRATIONS
from app.registry import MOCK_REGISTRY, MODULE_REGISTRY, build_architecture_map

DOCS_DIR = ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)


def write_architecture_md() -> None:
    arch = build_architecture_map()
    counts = arch["counts"]
    status_lines = "\n".join(f"| `{k}` | {v} |" for k, v in arch["by_status"].items())
    area_lines = "\n".join(f"| `{k}` | {v} |" for k, v in arch["by_area"].items())

    md = f"""# GigaLegal Demo 2026 — Архитектура (Этап 01)

> Сгенерировано автоматически из `app/registry.py` (`MODULE_REGISTRY`). Не редактируйте таблицы вручную.

## 1. Технологический стек (сохранён)
- **Backend:** Python 3.12.14, FastAPI 0.165.0, Pydantic 2.14.4
- **Storage:** SQLite 3.53.1 (`WAL`, `PRAGMA foreign_keys = ON`), обратимые миграции `schema_migrations`
- **Frontend:** HTML / CSS / Vanilla JS (`app/static/`)
- **Интеграции:** REST API (`/api/v1/*`, `X-API-Key`), MCP JSON-RPC 2.0 (`app/mcp_server.py`)
- **Алгоритмы без LLM:** `snowballstemmer` (RU), `Decimal`-калькулятор, `python-docx`, `difflib`
- **Не вводились:** Kafka, Neo4j, React (согласно требованиям этапа 01)

## 2. Шесть контуров и наложенные слои

```mermaid
flowchart LR
    WP["1. Рабочая среда (W01–W26)"] --> RO["2. Read-Only вход (G01, G04)"]
    RO --> COL["3. Собиратель (C01–C20)"]
    COL --> SNAP["4. Слепок (C19–C20)"]
    SNAP --> OUT["5. Выход (G03)"]
    OUT --> EXT["6. Внешняя платформа (X01–X04)"]
    WP <--> GW["Двусторонний интерактивный шлюз (G02 / C14)"]
    GW <--> COL
    GUIDE["Гид и оркестратор прогона (T01–T02)"] -.-> WP
    GUIDE -.-> COL
    GUIDE -.-> EXT
```

## 3. Сводка реестра модулей (построено из `MODULE_REGISTRY`)

- **Всего модулей:** {arch["total_modules"]}
  - `W01–W26` (Рабочая среда): {counts["workplace_w"]}
  - `C01–C20` (Собиратель и слепок): {counts["collector_c"]}
  - `G01–G04` (Шлюзы): {counts["gateways_g"]}
  - `X01–X04` (Внешняя платформа): {counts["external_x"]}
  - `T01–T02` (Гид / Демо-слой): {counts["guide_t"]}
- **Направленных зависимостей (рёбер карты):** {len(arch["edges"])}

### Распределение по статусам реализации

| Статус | Кол-во |
|---|---:|
{status_lines}

### Распределение по логическим областям (18 областей)

| Область | Кол-во |
|---|---:|
{area_lines}

## 4. Фактическая инвентаризация и карта повторного использования

| Источник (Read-Only ссылка) | Что пригодно к повторному использованию | Статус в GigaLegal_Demo_2026 |
|---|---|---|
| `GigaLegal_Demo_2026/app/` | FastAPI, SQLite WAL, MCP, spotlight-гид, `position`, `shift_object`, `skill_release`, `audit_event`, `Decimal`, `snowballstemmer`, `python-docx` | Используется |
| `zhkh_AI/src/legal_workplace/` | Кабинет, калькулятор (`calculate.py`, `bank_rates.py`), мастерская (`workshop.py`), интервью (`position_interview.py`), экспорты (`exports.py`) | Кандидат на этапы 02+ (без клиентских данных) |
| `zhkh_AI/src/legal_chat/` | Рабочее пространство скиллов (`skill_workspace.py`, `skills.py`) | Кандидат на этапы 02+ |
| `zhkh_AI/src/lawyer_profile/` | Применимость (`applicability.py`), вопросы (`questions.py`), модель (`model.py`) | Частично адаптировано |
| `zhkh_AI/src/privacy/sanitizer.py` | Живой фильтр ПДн для `G04` | Запланировано к подключению |
| `Interview/` | Скиллы интервью `S01–S16`, промпты и JSON-схемы (`turn`, `analysis`, `evolution`, `initiative`, `commands`) | Кандидат для `W20`/`C15` |
| `macros_Word/` | Шаблоны и интеграция с Word (`.dotm`) | Справочно для `W12` |
| `Praktika-MCP/` | Регрессионные проверки MCP | Справочно для `X02` |
| Выделенный движок графов | **Пробел:** отдельный переиспользуемый Python-пакет графов в workspace не найден | Используется клиентская визуализация |

## 5. Программный доступ к карте
- `GET /api/v1/architecture/map` — граф (узлы, рёбра, агрегаты, mock-реестр)
- `GET /api/v1/architecture/registry` — полный реестр с фильтрами `?contour=&area=&status=`
- `GET /api/v1/architecture/registry/{{module_id}}` — карточка одного модуля
- `GET /api/v1/architecture/mocks` — реестр симуляций
- `GET /api/v1/architecture/migrations` — состояние миграций, WAL и FK
- `GET /api/v1/architecture/security` — сводка границ безопасности
"""
    (DOCS_DIR / "ARCHITECTURE.md").write_text(md, encoding="utf-8")


def write_module_registry_md() -> None:
    rows = []
    for m in MODULE_REGISTRY:
        deps = ", ".join(m.dependencies) or "—"
        emitted = ", ".join(m.events_emitted) or "—"
        scenarios = ", ".join(m.scenarios) or "—"
        tests = ", ".join(m.tests) or "—"
        rows.append(
            f"| `{m.id}` | {m.title} | `{m.contour.value}` | `{m.area.value}` | "
            f"`{m.route}` | `{m.api_group}` | `{m.input_contract}` → `{m.output_contract}` | "
            f"{emitted} | {deps} | `{m.permissions}` | **`{m.status.value}`** | {scenarios} | {tests} |"
        )
    table = "\n".join(rows)
    md = f"""# MODULE_REGISTRY — Полный реестр модулей (W01–W26, C01–C20, G01–G04, X01–X04, T01–T02)

> Сгенерировано автоматически из `app/registry.py`. Всего модулей: **{len(MODULE_REGISTRY)}**.
> Статусы: `implemented` (реализовано), `partial` (частично / UI или шаблон), `mock` (симуляция алгоритма), `planned` (ещё не реализовано), `disabled` (отключено).

| ID | Название | Контур | Область | Маршрут | API-группа | Вход → Выход | События (emit) | Зависимости | Права | Статус | Сценарии | Тесты |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
{table}
"""
    (DOCS_DIR / "MODULE_REGISTRY.md").write_text(md, encoding="utf-8")


def write_contracts_md() -> None:
    md = """# CONTRACTS — Типизированные контракты системы

Реализация: `app/contracts.py` (Pydantic v2).

## 1. Общий контракт обработчика (`DomainHandler`)
И mock-, и реальные алгоритмы реализуют один и тот же интерфейс:

```python
class DomainHandler(ABC):
    handler_id: str
    mode: str  # "real" | "mock" | "partial"
    subscribed_types: tuple[str, ...]

    @abstractmethod
    def handle(self, event: EventEnvelope) -> HandlerResult: ...
```

- **Вход:** `EventEnvelope`
- **Выход:** `HandlerResult(ok, handler_id, mode, output, emitted_events, error)`
- **Замена алгоритма:** выполняется регистрацией нового обработчика в `EventBus` без изменения контракта вызывающего модуля.

## 2. Контракт события (`EventEnvelope`)
Обязательные и трассировочные поля:
- `event_id` (UUID, unique)
- `type` (тип события)
- `schema_version` (`"1.0"`)
- `occurred_at` (ISO-8601 UTC)
- `recorded_at` (ISO-8601 UTC)
- `producer` (ID модуля-источника, например `T02`, `W01`, `C05`)
- `actor_id` (идентификатор актора)
- `object_type` / `object_id` (ссылка на объект)
- `correlation_id` (идентификатор цепочки/прогона)
- `causation_id` (родительское событие)
- `payload` (JSON-объект)
- `demo_flag` (`true` для всех синтетических событий демо-стенда)
- `idempotency_key` (опциональный ключ идемпотентности; unique в БД)

## 3. Основные DTO и совместимость API
- `PositionDTO` — экспертная позиция (с битемпоральными полями и аргументацией `claim/ground/warrant/rebuttal`).
- `ShiftObjectDTO` — объект сдвига с диагностическими вопросами и `interrupt_decision`.
- `ExternalQueryDTO` — запрос к внешнему REST API (`X-API-Key`).
- `MigrationInfo` — метаданные применённой миграции SQLite.
- Все существующие маршруты `/api/v1/*` сохранены без ломающих изменений.
"""
    (DOCS_DIR / "CONTRACTS.md").write_text(md, encoding="utf-8")


def write_events_md() -> None:
    md = """# EVENTS — Устойчивый журнал и локальный диспетчер событий

Реализация: `app/event_bus.py` (таблицы `domain_event` и `event_dispatch_log` в SQLite WAL).

## 1. Механизмы
- **Устойчивый журнал:** каждое событие записывается в append-only таблицу `domain_event` до диспетчеризации.
- **Идемпотентность:** при повторной публикации с тем же `idempotency_key` или `event_id` возвращается `DispatchReceipt(duplicate=True, stored=False)` без создания дубля и повторного запуска обработчиков.
- **Обработка ошибок и повтор:** результат каждого обработчика фиксируется в `event_dispatch_log(status, attempts, last_error, output_json)`. Метод `EventBus.retry_failed(conn, event_id)` повторяет только упавшие обработчики с инкрементом `attempts`.
- **Обратная совместимость:** legacy-таблица `position_event` продолжает заполняться параллельно для всех шагов walkthrough и UI.

## 2. Базовые события цепочки (Этап 01)
| Тип события | Источник | Описание |
|---|---|---|
| `CONFLICT_DETECTED` | `W01` / `W08` / `C11` / `T02` | Зафиксировано расхождение ответа ИИ с позицией или изменение НПА |
| `BITEMPORAL_CHECKED` | `C09` / `T02` | Разделены даты `valid_time` и `recorded_time` |
| `SELF_CHECK_DONE` | `C07` / `T02` | Оценены затронутые узлы и `interrupt_decision` |
| `INTERVIEW_CAPTURED` | `W20` / `C15` / `T02` | Зафиксирован ответ эксперта на диагностические вопросы |
| `SHIFT_PACKAGED` | `C16` / `T02` | Позиция упакована, связанные узлы переведены в `needs_review`, собран `SKILL.md` |
| `RELEASE_PUBLISHED` | `G03` / `T02` | Релиз опубликован для внешнего REST/MCP доступа |

## 3. API журнала
- `GET /api/v1/domain-events?limit=50&correlation_id=...`
- `POST /api/v1/domain-events/publish`
"""
    (DOCS_DIR / "EVENTS.md").write_text(md, encoding="utf-8")


def write_data_model_md() -> None:
    mig_rows = "\n".join(
        f"| `{m.version}` | `{m.name}` | `{m.checksum}` | {'Нет (ядро)' if m.version == '001' else 'Да (`down_sql`)'} |"
        for m in MIGRATIONS
    )
    md = f"""# DATA_MODEL — Модель данных SQLite и миграции

Реализация: `app/migrations.py`, `app/db.py`.

## 1. Настройки БД
- Режим журналирования: **`PRAGMA journal_mode = WAL`**
- Целостность ссылок: **`PRAGMA foreign_keys = ON`** (устанавливается на каждом соединении)
- Синтетические данные: отдельный файл `data/demo.sqlite3` (не попадает в Git) и маркер в таблице `demo_synthetic_meta`.
- Резервная копия перед миграциями этапа 01: `backups/demo.sqlite3.pre-stage01.bak` (игнорируется Git).

## 2. Таблицы
### Базовые таблицы (миграция `001`)
- `profile` — авторские экспертные профили
- `workplace_case` — синтетические кейсы рабочей среды (`raw_text` vs `sanitized_text`, `pii_findings_json`)
- `position` — экспертные позиции (статусы, `valid_time`/`recorded_time`, `claim`/`ground`/`warrant`/`rebuttal`)
- `shift_object` — объекты сдвига (`norm_shift` / `method_seam`)
- `position_event` — legacy append-only журнал шагов
- `skill_release` — версионируемые релизы `SKILL.md`
- `audit_event` — аудит действий
- `api_usage_log` — учёт внешних REST/MCP вызовов

### Новые таблицы этапа 01 (миграция `002`)
- `schema_migrations` — журнал применённых миграций с checksum
- `domain_event` — устойчивый идемпотентный журнал событий (`EventEnvelope`)
- `event_dispatch_log` — журнал доставки, попыток и ошибок обработчиков (`ON DELETE CASCADE` FK)
- `demo_synthetic_meta` — метаданные синтетического стенда (`dataset_kind=synthetic_demo_only`)

## 3. Реестр миграций
| Версия | Имя | Checksum | Обратимость |
|---|---|---|---|
{mig_rows}
"""
    (DOCS_DIR / "DATA_MODEL.md").write_text(md, encoding="utf-8")


def write_mock_registry_md() -> None:
    rows = "\n".join(
        f"| `{mk.mock_id}` | `{mk.module_id}` | {mk.component} | `{mk.status.value}` | "
        f"{mk.what_is_real} | {mk.what_is_simulated} | `{mk.contract_name}` | {mk.replacement_target} |"
        for mk in MOCK_REGISTRY
    )
    md = f"""# MOCK_REGISTRY — Реестр симуляций (честная маркировка)

> Симулируется **алгоритм**, но не **связь**: каждый mock принимает типизированный вход, сохраняет результат, публикует событие и передаёт данные следующему модулю.

| Mock ID | Модуль | Компонент | Статус | Что реально работает | Что симулируется | Контракт | Цель замены |
|---|---|---|---|---|---|---|---|
{rows}
"""
    (DOCS_DIR / "MOCK_REGISTRY.md").write_text(md, encoding="utf-8")


def write_security_boundaries_md() -> None:
    md = """# SECURITY_BOUNDARIES — Границы безопасности и изоляции

## 1. Данные и конфиденциальность
- Используются **исключительно синтетические данные** (`demo_synthetic_meta.dataset_kind = synthetic_demo_only`).
- Реальные клиентские архивы и внутренние рабочие системы автора **не подключены** (`client_archives_connected = false`).
- Внешний REST API и экспорт DOCX используют только `sanitized_text` (обезличенный текст).

## 2. Изоляция контуров
- **Рабочая среда → Собиратель:** только через Read-Only входной шлюз (`G01`) и фильтр ПДн (`G04`).
- **Собиратель → Рабочая среда:** прямая запись в кейсы рабочей среды запрещена; диалог идёт через двусторонний интерактивный шлюз (`G02`).
- **Слепок → Внешняя платформа:** публикуются только позиции со статусом `confirmed` через выходной шлюз (`G03`).

## 3. Аутентификация и контроль доступа
- Внешние REST-эндпоинты (`/api/v1/external/profiles`, `/api/v1/external/apply`) требуют заголовок `X-API-Key` (при отсутствии или ошибке — HTTP `401`).
- MCP-сервер (`app/mcp_server.py`) работает строго в режиме **read-only** (6 инструментов).
- Ключи, локальные БД (`data/*.sqlite3*`), резервные копии (`backups/`) и `.env` исключены из Git через `.gitignore`.
"""
    (DOCS_DIR / "SECURITY_BOUNDARIES.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    write_architecture_md()
    write_module_registry_md()
    write_contracts_md()
    write_events_md()
    write_data_model_md()
    write_mock_registry_md()
    write_security_boundaries_md()
    print(f"Generated 7 Stage 01 documents in {DOCS_DIR}")
