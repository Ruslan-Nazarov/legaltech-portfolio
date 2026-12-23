# DATA_MODEL — Модель данных SQLite и миграции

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
| `001` | `baseline_schema` | `8a8d87aa28bb53a1` | Нет (ядро) |
| `002` | `event_bus_and_governance` | `abcd58cd16c1b984` | Да (`down_sql`) |
| `003` | `workplace_modules` | `aa0f645a5a2e30c0` | Да (`down_sql`) |
| `004` | `intellectual_workspace` | `d305c7952b6e353f` | Да (`down_sql`) |
| `005` | `collector_gateway` | `1586e4c584ff42e0` | Да (`down_sql`) |
| `006` | `professional_profile` | `5393315b34e16986` | Да (`down_sql`) |
| `007` | `output_gateway` | `d23e2d87599b87c2` | Да (`down_sql`) |
| `008` | `demo_engine` | `5fd9d3ed991f94c1` | Да (`down_sql`) |
