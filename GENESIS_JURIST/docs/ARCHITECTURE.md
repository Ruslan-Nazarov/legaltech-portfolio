# GigaLegal Demo 2026 — Архитектура (Этап 01)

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

- **Всего модулей:** 56
  - `W01–W26` (Рабочая среда): 26
  - `C01–C20` (Собиратель и слепок): 20
  - `G01–G04` (Шлюзы): 4
  - `X01–X04` (Внешняя платформа): 4
  - `T01–T02` (Гид / Демо-слой): 2
- **Направленных зависимостей (рёбер карты):** 88

### Распределение по статусам реализации

| Статус | Кол-во |
|---|---:|
| `implemented` | 27 |
| `mock` | 9 |
| `partial` | 20 |

### Распределение по логическим областям (18 областей)

| Область | Кол-во |
|---|---:|
| `audit` | 3 |
| `authoring` | 4 |
| `collector` | 11 |
| `communication` | 5 |
| `demo` | 2 |
| `external` | 3 |
| `gateway` | 3 |
| `graphs` | 2 |
| `information` | 3 |
| `ingestion` | 2 |
| `instructions` | 3 |
| `legal` | 4 |
| `profile` | 3 |
| `releases` | 2 |
| `tools` | 4 |
| `workplace` | 2 |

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
- `GET /api/v1/architecture/registry/{module_id}` — карточка одного модуля
- `GET /api/v1/architecture/mocks` — реестр симуляций
- `GET /api/v1/architecture/migrations` — состояние миграций, WAL и FK
- `GET /api/v1/architecture/security` — сводка границ безопасности
