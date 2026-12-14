# Legal Workspace — Integrated Legal Workflow Environment

**Legal Workspace** is a modular architecture for legal knowledge work combining the **Serpilis** desktop shell, a **Microsoft Word** add-in (`LegalConsultant.dotm`), **browser extensions**, the **Legal Verifier** offline extractor, **LegalKnowledgeGateway**, **fail-closed AI pipelines**, and a sandboxed **read-only MCP server**.

> **Showcase Status:** This public showcase presents the architecture and product capabilities without closed source code. Proprietary/employer-specific adapters (Aktion / `1jur.ru` / `hotline`) are strictly excluded.

## Core Subsystems

1. **Microsoft Word & VBA Macros (`LegalConsultant.dotm`):** Custom Ribbon UI (`customUI.xml`) + 10 VBA modules communicating with local `word_bridge` over loopback HTTP (`X-Serpilis-Token`).
2. **Serpilis Desktop Shell & `word_bridge`:** C# desktop shell (v2.0.2.0) + Python HTTP/JSON bridge for deterministic `legal_calculators`, `legal_clipboard` (with secret filtering), and `legal_findings_engine`.
3. **Browser Extensions:** Universal `createSearchCore` + IndexedDB LRU cache (32 MB) + sidePanel + prompt bridge (cleanly separated from closed `1jur.ru` adapters).
4. **`Legal Verifier`:** Offline citation extractor and formal document checker (`v0.2.1`); online act verification requires connecting an open/partner source adapter (`DisabledVerificationProvider` when unconfigured).
5. **`LegalKnowledgeGateway` & AI Integration:** Federated read-only gateway over Praktika, Findings DB, and `FileArchiveIndex`, paired with fail-closed `OutboundPrivacyGuard` and Windows AppContainer MCP (`SerpilisMcpRo`).

## Screenshots (Fresh, Synthetic-Data-Only)

- [Legal Workspace Architecture Overview](screenshots/01_workspace_overview.png)
- [Deterministic Calculator & Formal Verification](screenshots/02_workspace_calculators_and_verifier.png)

## Portfolio Navigation

- [Portfolio Hub](../PORTFOLIO_HUB/README_EN.md)
- [Praktika — Expert Knowledge Engine](../PRAKTIKA_SHOWCASE/README_EN.md)
- [Legal Monitor](../LEGAL_MONITOR_SHOWCASE/README_EN.md)

See also: [ARCHITECTURE.mmd](ARCHITECTURE.mmd), [COMPONENTS_AND_STATUS.md](COMPONENTS_AND_STATUS.md), [DEMO_SCENARIO.md](DEMO_SCENARIO.md), [COMMERCIAL_POSITIONING.md](COMMERCIAL_POSITIONING.md), [LIMITATIONS.md](LIMITATIONS.md).
