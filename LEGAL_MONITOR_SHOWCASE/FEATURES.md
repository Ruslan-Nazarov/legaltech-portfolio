# Реализованные возможности и статус компонентов (`Legal Monitor`)

## Реализовано и проверено (19/19 `pytest` PASSED)
- Хранилище документов и оригиналов (`SQLite` + `FTS5` + `OriginalFileStore` с SHA-256).
- Дедупликация поступлений (`deduplication`).
- Версионирование и сравнение редакций (`document_versions`: `add_edition`, `list_editions`, `compare_editions`).
- Извлечение дат вступления в силу (`legal_calendar`), защита подтверждённых событий при пересинхронизации и экспорт `.ics` (без относительных неподтверждённых дат).
- `BudgetController` (резервирование квот, fail-closed при недоступности шлюза, кэш анализа).
- Адаптеры `local_import`, `pravo_gov`, `vsrf`, `minstroy`, `consultant_rss`, `garant_rss` (адаптер `roskvartal_rss` отключён из-за 404 на внешнем RSS).
- Веб-интерфейс FastAPI (`app.py`, `index.html`, `app.js`, `styles.css`) и планировщик (`scheduler`).

## Незавершённые / требующие доработки компоненты
- Прямая интеграция с `Google Calendar API` (подготовлен payload `prepare_google_calendar_payload`, без живого OAuth-клиента).
- Источники для Республики Казахстан (`adilet.zan.kz`, Нацбанк РК) — требуют написания отдельных адаптеров по контракту `source_adapters/base.py`.
- Онлайн-верификация ссылок через `legal_verifier` зависит от внешнего провайдера проверки.
