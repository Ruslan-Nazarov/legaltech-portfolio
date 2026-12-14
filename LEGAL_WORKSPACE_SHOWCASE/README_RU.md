# Legal Workspace — Комплексная среда организации работы юриста

**Legal Workspace** — модульная архитектура рабочего места юриста, объединяющая настольную оболочку **«Серпіліс»**, надстройку **Microsoft Word** (`LegalConsultant.dotm`), **браузерные расширения**, оффлайн-экстрактор **Legal Verifier**, федеративный шлюз знаний **LegalKnowledgeGateway**, **ИИ-конвейеры с fail-closed защитой данных** и изолированный **MCP-контур**.

> **Статус витрины:** Публичная витрина представляет архитектурную и продуктовую концепцию без публикации закрытого исходного кода. Внутренние адаптеры к закрытым системам работодателя (Актион / `1jur.ru` / `hotline`) **полностью исключены** из публичного контура.

## Ключевые подсистемы

1. **Microsoft Word и VBA-макросы (`LegalConsultant.dotm`):**
   - Кастомная лента (`customUI.xml`, 4 группы команд) и 10 VBA-модулей (`Formatting.bas`, `Clipboard.bas`, `TextCheck.bas`, `Hyperlinks.bas`, `Archive.bas`, `Settings.bas`, `Integration.bas` и др.).
   - HTTP-взаимодействие с локальным мостом `word_bridge` (`127.0.0.1`, заголовок `X-Serpilis-Token`).
2. **Настольная оболочка «Серпіліс» и локальный мост (`word_bridge.py`):**
   - C#-оболочка (v2.0.2.0) + локальный HTTP+JSON сервер для Word, расширений и утилит (`legal_calculators`, `legal_clipboard`, `legal_findings_engine`).
3. **Браузер и юридические расширения:**
   - Универсальное ядро поиска (`createSearchCore`), локальный LRU-кэш документов в IndexedDB (32 МБ), боковая панель и мост отправки промптов.
   - *Отделение от инфраструктуры Актиона:* парсеры и контент-скрипты под `1jur.ru` / `hotline` относятся к закрытому контуру и в публичный портфель не включаются.
4. **`Legal Verifier` (формальная проверка) и поиск источников:**
   - Оффлайн-пакет (`v0.2.1`) извлекает и нормализует ссылки на НПА и судебные акты, проверяет формальные дефекты документа.
   - *Честный статус:* фактическая онлайн-проверка существования актов в рабочем коде зависит от внешнего провайдера; без подключённого открытого/партнёрского API действует заглушка `DisabledVerificationProvider`.
5. **`LegalKnowledgeGateway` и интеграция с ИИ:**
   - Единый read-only шлюз над `Praktika`, базой находок (`legal_findings_engine`) и локальным архивом (`FileArchiveIndex` с проверкой `AllowedRootsPolicy`).
   - ИИ-шлюз с `OutboundPrivacyGuard` (fail-closed), многораундовым планировщиком поиска (`deep_legal_search`, до 8 раундов) и read-only MCP в Windows AppContainer (`SerpilisMcpRo`).

## Скриншоты (новые, исключительно на синтетических данных)

- [Архитектурный контур рабочего места юриста](screenshots/01_workspace_overview.png)
- [Детерминированный калькулятор и формальная проверка](screenshots/02_workspace_calculators_and_verifier.png)

## Навигация по портфолио

- [Общий хаб портфолио (LegalTech Portfolio)](../PORTFOLIO_HUB/README_RU.md)
- [Praktika — Expert Knowledge Engine](../PRAKTIKA_SHOWCASE/README_RU.md)
- [Legal Monitor — Правовой мониторинг](../LEGAL_MONITOR_SHOWCASE/README_RU.md)

См. также: [ARCHITECTURE.mmd](ARCHITECTURE.mmd), [COMPONENTS_AND_STATUS.md](COMPONENTS_AND_STATUS.md), [DEMO_SCENARIO.md](DEMO_SCENARIO.md), [COMMERCIAL_POSITIONING.md](COMMERCIAL_POSITIONING.md), [LIMITATIONS.md](LIMITATIONS.md).
