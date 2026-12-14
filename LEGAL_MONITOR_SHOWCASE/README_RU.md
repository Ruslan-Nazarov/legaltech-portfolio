# Legal Monitor — Система правового мониторинга и юридического календаря

**Legal Monitor** — автономная система отслеживания изменений законодательства, версионирования и сравнения редакций нормативных актов, извлечения юридически значимых дат в календарь (`.ics`) и контроля бюджета ИИ-запросов.

> **Статус витрины:** Демонстрационная версия (`legal-monitor-demo`) работает на полностью синтетических данных. Исходный код в публичную витрину не включён.

## Ключевые возможности

1. **Сбор и лента правовых изменений:**
   - Адаптеры открытых источников (`pravo_gov`, `vsrf`, `minstroy`, `consultant_rss`, `garant_rss`) + локальный импорт (`local_import`).
   - Дедупликация, классификация по темам и полнотекстовый поиск SQLite FTS5.
2. **Редакции и сравнение версий (`document_versions`):**
   - Идемпотентное хранение редакций нормативных актов с привязкой к датам вступления в силу.
   - Построчное и структурное сравнение редакций (`compare_editions`).
3. **Юридический календарь и уведомления (`legal_calendar`):**
   - Автоматическое извлечение дат вступления в силу и контрольных сроков из текстов актов.
   - Ручное подтверждение событий и экспорт в формат `.ics` (относительные даты без подтверждения не попадают в `.ics`).
4. **Fail-closed контроль бюджета ИИ (`BudgetController`):**
   - Лимиты токенов, резервирование квот и кэширование результатов анализа.
5. **Интеграции:**
   - Контракты для подключения к `Praktika-MCP` и `Legal Workspace` («Серпіліс»).

## Скриншоты демонстрационного стенда

- [Лента правовых новостей](screenshots/01_news_feed.png)
- [Документы и редакции актов](screenshots/02_document_editions.png)
- [Юридический календарь](screenshots/03_legal_calendar.png)
- [Источники данных](screenshots/04_sources.png)

## Навигация по портфолио

- [Общий хаб портфолио (LegalTech Portfolio)](../PORTFOLIO_HUB/README_RU.md)
- [Praktika — Expert Knowledge Engine](../PRAKTIKA_SHOWCASE/README_RU.md)
- [Legal Workspace — Рабочее место юриста](../LEGAL_WORKSPACE_SHOWCASE/README_RU.md)

См. также: [ARCHITECTURE.mmd](ARCHITECTURE.mmd), [FEATURES.md](FEATURES.md), [DEMO_SCENARIO.md](DEMO_SCENARIO.md), [COMMERCIAL_POSITIONING.md](COMMERCIAL_POSITIONING.md), [LIMITATIONS.md](LIMITATIONS.md).
