# Praktika — Expert Knowledge Engine & MCP (Demo Showcase)

**Praktika** is a technology engine for capturing domain expert positions, compiling verifiable AI instructions (skills), and exposing a local knowledge base to external AI assistants via **Model Context Protocol (MCP)**.

> **Demo Status:** This showcase describes an isolated demonstration build (`praktika-demo`) running exclusively on **from-scratch synthetic data**. Source code is not included in the public showcase. Offline model responses and demo vectors are simulated; see [limitations](LIMITATIONS.md).

## Core Capabilities

1. **Expert Profile (6 Blocks) & Edit-Based Rule Extraction:**
   - Structured questionnaire and confirmed positions with explicit applicability scopes (`application_scope`).
   - Diff-based rule extraction (`difflib.ndiff`) from human edits of draft answers, requiring explicit user confirmation.
2. **Skill Workshop (11 Fields):**
   - Instruction builder, immutable revisions (`compare_revisions`), 6-class defect review with exact quote verification, and an isolated trial sandbox.
   - Bundle export: `SKILL.md`, `SYSTEM_PROMPT.md`, `PLAYBOOK.md`.
3. **Local Hybrid Search & Privacy Sanitizer:**
   - SQLite FTS5 + vector search, hot-swappable corpus via `active-corpus.json` (fail-closed, no fallback to raw archives).
   - Multi-stage local PII/identifier masking.
4. **Read-Only MCP Server (`Praktika-MCP`):**
   - 8 read-only tools (`ping`, `corpus_stats`, `search_consultations`, `search_books`, `semantic_search`, `fetch_document`, `search_legal_positions`, `search_all`) with runtime redaction.

## Demo Screenshots

- [Main Workspace](screenshots/01_main_workspace.png)
- [Expert Profile (6 Tabs)](screenshots/02_profile_6_blocks.png)
- [Skill Workshop](screenshots/03_skills_workshop.png)
- [Skill Revisions Diff](screenshots/04_skills_revisions_diff.png)
- [Posts & Showcase](screenshots/05_posts_showcase.png)

## Cross-Domain & Regional Applicability

The profile, edit-learning, skill workshop, and MCP core are corpus-agnostic. The demo includes synthetic Kazakhstan (`[СИНТЕТИЧЕСКИЙ КЕЙС РК]`) and cross-domain consulting examples. Real-world localization requires connecting official regulatory feeds and adapting regional identifier patterns in the sanitizer.

## Cooperation Models

1. **Paid Pilot** — deployment on partner test data with search and skill quality evaluation.
2. **Technology License** — on-premise / private-cloud engine licensing.
3. **Joint Integration** — custom connectors, profile schemas, and MCP integration for partner platforms.

See also: [ARCHITECTURE.mmd](ARCHITECTURE.mmd), [DEMO_SCENARIO.md](DEMO_SCENARIO.md), [PRODUCT_PASSPORT.md](PRODUCT_PASSPORT.md), [COOPERATION_MODELS.md](COOPERATION_MODELS.md), [LIMITATIONS.md](LIMITATIONS.md).
