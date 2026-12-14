# Legal Monitor — Regulatory Tracking & Legal Calendar System

**Legal Monitor** is a standalone system for tracking legislative changes, storing and comparing regulatory act editions, extracting legally significant dates into an `.ics` calendar, and enforcing AI token budget controls.

> **Showcase Status:** The demo build (`legal-monitor-demo`) runs exclusively on synthetic data. Source code is not included in this public showcase.

## Core Capabilities

1. **Multi-Source Collection & News Feed:**
   - Open public feed adapters (`pravo_gov`, `vsrf`, `minstroy`, `consultant_rss`, `garant_rss`) plus `local_import`.
   - Deduplication, topic classification, and SQLite FTS5 full-text search.
2. **Act Editions & Diff Comparison (`document_versions`):**
   - Idempotent storage of act editions with effective-date metadata and structural comparison (`compare_editions`).
3. **Legal Calendar & Notifications (`legal_calendar`):**
   - Automated extraction of effective dates and deadlines, human confirmation workflow, and `.ics` export (unconfirmed relative dates are excluded from `.ics`).
4. **Fail-Closed AI Budget Control (`BudgetController`):**
   - Token quota reservations, safety buffers, and response caching.

## Screenshots

- [News Feed](screenshots/01_news_feed.png)
- [Documents & Editions](screenshots/02_document_editions.png)
- [Legal Calendar](screenshots/03_legal_calendar.png)
- [Data Sources](screenshots/04_sources.png)

## Portfolio Navigation

- [Portfolio Hub (LegalTech Systems)](../PORTFOLIO_HUB/README_EN.md)
- [Praktika — Expert Knowledge Engine](../PRAKTIKA_SHOWCASE/README_EN.md)
- [Legal Workspace](../LEGAL_WORKSPACE_SHOWCASE/README_EN.md)

See also: [ARCHITECTURE.mmd](ARCHITECTURE.mmd), [FEATURES.md](FEATURES.md), [DEMO_SCENARIO.md](DEMO_SCENARIO.md), [COMMERCIAL_POSITIONING.md](COMMERCIAL_POSITIONING.md), [LIMITATIONS.md](LIMITATIONS.md).
