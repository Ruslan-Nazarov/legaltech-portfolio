# ACCEPTANCE_REPORT — Итоговая приёмка (Этап 08 из 08)

**Проект:** GigaLegal Demo 2026 (Редакция 2.0)
**Дата приёмки:** 2026-12-22
**Статус стенда:** Архитектурно полный демонстрационный стенд на 100% синтетических данных (**не промышленная система**).

## 1. Сводка готовности
- **Модулей в реестре:** 56 (`implemented`: 27, `partial`: 20, `mock`: 9, `disabled`: 0)
- **Рёбер архитектурной карты:** 88
- **Записей в `MOCK_REGISTRY`:** 12
- **Обратимые миграции SQLite WAL:** `001`–`008` (64 таблицы, `PRAGMA foreign_keys = ON` в `app/db.py`)
- **Демо-сценарии:** 13 (`OVERVIEW` + `D01`–`D12`, 50 шагов, `seed_key = gigalegal-demo-2026-v2`)
- **Автотесты:** **56 / 56 OK** (49 тестов этапов 00–07 + 7 новых сквозных приёмочных тестов `tests/test_stage08_acceptance.py`)
- **Браузерная проверка (1920×1080 и 1366×768):** **PASS** (после исправления 2 выявленных дефектов UI: перекрытие/выход верхней панели и обрезка футера Spotlight-карточки)

## 2. Матрица всех модулей (56: W01–W26, C01–C20, G01–G04, X01–X04, T01–T02)

| ID | Экран / Название | Маршрут | Вход → Выход | События (emit) | Связи (deps) | Сценарии | Режим | Тесты (в реестре) | Факт |
|---|---|---|---|---|---|---|---|---|---|
| `W01` | Консультации | `#/consultations` | `CaseQueryDTO / CaseAnswerUpdate → CaseDetailDTO / DOCX` | CASE_OPENED, CASE_EDITED, CONFLICT_DETECTED | W03, W09, W12, G04 | DEMO-101, DEMO-102, DEMO-103, DEMO-201 | `implemented` | test_docx_export, test_walkthrough_six_steps_and_needs_review | OK |
| `W02` | Парсер ситуации | `#/parser` | `SanitizedTextDTO → SituationParse10LevelsDTO` | case.parsed | W01, G04 | DEMO-101, DEMO-103 | `partial` | test_end_to_end_consultation_flow | OK |
| `W03` | Правовая база | `#/legalbase` | `LegalSearchQueryDTO → LegalDocumentListDTO` | LEGAL_SOURCE_OPENED | — | DEMO-101, DEMO-102, DEMO-103, DEMO-201 | `partial` | test_legal_base_and_edition_diff | OK |
| `W04` | Исследователь | `#/researcher` | `ResearchTaskDTO → ResearchBriefDTO` | research.created | W03, W05 | DEMO-101, DEMO-103 | `partial` | test_news_factcheck_research_chain, test_law_change_creates_research_task | OK |
| `W05` | Верификатор | `#/verifier` | `ReferenceListDTO → VerificationReportDTO` | REFERENCES_VERIFIED | W03 | DEMO-101, DEMO-102, DEMO-103, DEMO-201 | `mock` | test_health_and_static_ui | OK |
| `W06` | Новостник | `#/news` | `NewsFilterDTO → NewsFeedDTO` | news.discovered | W03, W07 | DEMO-101, DEMO-102, DEMO-103, DEMO-201 | `partial` | test_news_factcheck_research_chain | OK |
| `W07` | Фактчекер | `#/factcheck` | `ClaimCheckDTO → FactcheckVerdictDTO` | factcheck.completed | W03, W05 | DEMO-101 | `mock` | test_news_factcheck_research_chain | OK |
| `W08` | Мониторинг НПА | `#/monitoring` | `SimulateNlaRequest → PositionReviewFlagDTO` | CONFLICT_DETECTED, NLA_CHANGE_DETECTED | W03, C06 | DEMO-102 | `mock` | test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `W09` | Калькуляторы | `#/tools` | `CalcRequest → CalcResultDTO` | CALCULATION_EXECUTED | — | DEMO-101, DEMO-102, DEMO-103, DEMO-201 | `implemented` | test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `W10` | Графы | `#/graphs` | `GraphQueryDTO → GraphPayloadDTO` | GRAPH_QUERIED | W03, C17 | DEMO-101, DEMO-103 | `partial` | — (пробел привязки) | OK |
| `W11` | Буфер | `#/buffer` | `BufferSnippetDTO → BufferItemDTO` | tool.executed | — | DEMO-101, DEMO-103 | `implemented` | test_calculators_and_buffer | OK |
| `W12` | Редактор документов | `#/editor` | `CaseAnswerUpdate → DOCX / Markdown` | DOCUMENT_EXPORTED | W01, G04 | DEMO-101, DEMO-103 | `partial` | test_docx_export | OK |
| `W13` | Библиотека | `#/materials` | `LibraryFilterDTO → MaterialListDTO` | MATERIAL_READ_PERMISSION_CHANGED | G01 | DEMO-101, DEMO-103 | `partial` | — (пробел привязки) | OK |
| `W14` | Авторская мастерская | `#/authoring` | `ReviseDocReq → DocumentRevisionDTO` | document.revised | W13, C05 | DEMO-101, DEMO-103 | `implemented` | test_article_with_revisions | OK |
| `W15` | Находки | `#/findings` | `FindingDTO → FindingListDTO` | document.finding_recorded | W04, W13 | DEMO-101, DEMO-103 | `implemented` | test_documents_and_findings_versioning | OK |
| `W16` | Скиллы | `#/skills` | `SkillCompileRequest → SkillReleaseDTO` | SKILL_RELEASE_COMPILED | C16, C19, G03 | DEMO-101, DEMO-103 | `implemented` | test_walkthrough_six_steps_and_needs_review, test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `W17` | Промпты | `#/prompts` | `InstrVersionReq → InstructionVersionDTO` | prompt.revised | W16 | DEMO-101, DEMO-103 | `implemented` | test_skill_revision_ab_test_and_feedback | OK |
| `W18` | Полигон | `#/playground` | `PlaygroundRequest → PlaygroundComparisonDTO` | PLAYGROUND_EVALUATED | W16, X04 | DEMO-101, DEMO-103 | `mock` | test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `W19` | Диалоги | `#/discussions` | `DialogMessageDTO → DialogThreadDTO` | DIALOG_MESSAGE_POSTED | G02 | DEMO-101, DEMO-103 | `partial` | — (пробел привязки) | OK |
| `W20` | Интервью | `#/interview` | `InterviewExtractRequest → PositionCandidateDTO` | INTERVIEW_CAPTURED | G02, C15 | DEMO-101, DEMO-103 | `partial` | test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `W21` | Многоголосие | `#/polyphony` | `PolyphonyTurnReq → PolyphonySessionDTO` | discussion.completed | W19 | DEMO-101 | `partial` | test_polyphony_discussion_three_ai_roles | OK |
| `W22` | Анкеты | `#/surveys` | `SurveyReq → SurveyResponseDTO` | — | C13 | DEMO-101 | `implemented` | test_survey_and_dialogs | OK |
| `W23` | Обратная связь | `#/feedback` | `FeedbackEntryReq → FeedbackEntryDTO` | feedback.recorded | W16 | DEMO-101, DEMO-103, DEMO-201 | `implemented` | test_skill_revision_ab_test_and_feedback | OK |
| `W24` | Справочники | `#/directories` | `DirectoryQueryDTO → DirectoryEntryListDTO` | — | — | DEMO-101, DEMO-102, DEMO-103 | `implemented` | test_calculators_and_buffer | OK |
| `W25` | Конструктор запросов | `#/query-builder` | `QuerySpecDTO → StructuredQueryDTO` | QUERY_BUILT | W03 | DEMO-101, DEMO-102 | `partial` | test_legal_base_and_edition_diff | OK |
| `W26` | Сравнение НПА | `#/npa-diff` | `NpaDiffRequestDTO → UnifiedDiffDTO` | NPA_DIFF_COMPUTED | W03, W08 | DEMO-101, DEMO-102 | `implemented` | test_legal_base_and_edition_diff | OK |
| `C01` | Источники | `#/collector/sources` | `SourceDescriptorDTO → SourceRegistryDTO` | SOURCE_REGISTERED | G01 | DEMO-101, DEMO-103 | `implemented` | test_stage04_collector | OK |
| `C02` | Наблюдение | `#/collector/observe` | `ObservationEventDTO → ObservationAckDTO` | OBSERVATION_CAPTURED | G01, C01 | DEMO-101, DEMO-103 | `mock` | test_walkthrough_six_steps_and_needs_review | OK |
| `C03` | Нормализация | `#/collector/normalize` | `RawArtifactDTO → NormalizedArtifactDTO` | ARTIFACT_NORMALIZED | C02, G04 | DEMO-101, DEMO-103 | `implemented` | test_stage04_collector | OK |
| `C04` | Классификация | `#/collector/classify` | `NormalizedArtifactDTO → ClassificationDTO` | ARTIFACT_CLASSIFIED | C03 | DEMO-101, DEMO-103 | `mock` | test_stage04_collector | OK |
| `C05` | Экстракция | `#/collector/extract` | `ExtractEditRequest → PositionCandidateDTO` | CANDIDATE_EXTRACTED, CONFLICT_DETECTED | C02 | DEMO-101, DEMO-102, DEMO-103, DEMO-201 | `partial` | test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `C06` | Сопоставление | `#/collector/match` | `PositionCandidateDTO → ApplicabilityMatchDTO` | MATCH_COMPLETED | C05 | DEMO-101, DEMO-103, DEMO-201 | `implemented` | test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `C07` | Диагностика | `#/collector/diagnose` | `ShiftObjectDTO → DiagnosticPlanDTO` | SELF_CHECK_DONE | C06, C09 | DEMO-101, DEMO-103 | `partial` | test_walkthrough_six_steps_and_needs_review | OK |
| `C08` | Исследование | `#/collector/research` | `ShiftObjectDTO → CollectorResearchDTO` | COLLECTOR_RESEARCH_DONE | W04, C07 | DEMO-101, DEMO-103 | `mock` | test_stage04_collector | OK |
| `C09` | История (битемпоральность) | `#/collector/history` | `BitemporalCheckDTO → BitemporalEventDTO` | BITEMPORAL_CHECKED | C05 | DEMO-101, DEMO-103 | `implemented` | test_walkthrough_six_steps_and_needs_review | OK |
| `C10` | Причинный анализ | `#/collector/causal` | `ShiftObjectDTO → CausalChainDTO` | CAUSAL_LINK_RECORDED | C09 | DEMO-101 | `partial` | test_stage04_collector | OK |
| `C11` | Противоречия | `#/collector/conflicts` | `ConflictPairDTO → ConflictRecordDTO` | CONFLICT_DETECTED | C06 | DEMO-101, DEMO-103 | `mock` | test_walkthrough_six_steps_and_needs_review | OK |
| `C12` | Гипотезы | `#/collector/hypotheses` | `ConflictRecordDTO → HypothesisListDTO` | HYPOTHESIS_PROPOSED | C11 | DEMO-101, DEMO-103 | `implemented` | test_stage04_collector | OK |
| `C13` | Вопросы | `#/collector/questions` | `DiagnosticPlanDTO → QuestionQueueDTO` | QUESTION_QUEUED | C07 | DEMO-101, DEMO-103 | `partial` | test_mcp_fetch_shift | OK |
| `C14` | Интерактивный шлюз (модуль) | `#/collector` | `GatewayMessageDTO → GatewayReplyDTO` | GATEWAY_MESSAGE_SENT | G02, C13 | DEMO-101, DEMO-103 | `partial` | — (пробел привязки) | OK |
| `C15` | Интервью (собиратель) | `#/collector/interview` | `InterviewAnswerDTO → ShiftObjectDTO` | INTERVIEW_CAPTURED | C13, C14, W20 | DEMO-101, DEMO-103 | `partial` | test_walkthrough_six_steps_and_needs_review | OK |
| `C16` | Обновление модели | `#/collector/model` | `PositionStatusUpdate → PositionDTO` | POSITION_CONFIRMED, SHIFT_PACKAGED | C09, C15 | DEMO-101, DEMO-103 | `implemented` | test_walkthrough_six_steps_and_needs_review, test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `C17` | Графы (собиратель) | `#/collector/graphs` | `GraphUpdateDTO → GraphSnapshotDTO` | GRAPH_UPDATED | C16 | DEMO-101, DEMO-103 | `implemented` | test_stage05_profile | OK |
| `C18` | Качество | `#/collector/quality` | `QualityCheckRequestDTO → QualityReportDTO` | QUALITY_CHECKED | C16 | DEMO-101, DEMO-103 | `implemented` | test_stage04_collector | OK |
| `C19` | Версии | `#/collector/versions` | `SkillCompileRequest → SkillReleaseDTO` | RELEASE_COMPILED | C16 | DEMO-101, DEMO-103 | `implemented` | test_walkthrough_six_steps_and_needs_review | OK |
| `C20` | Первичный слепок | `#/collector/snapshot` | `ProfileId → ProfileSnapshotDTO` | SNAPSHOT_BUILT | C16, C19 | DEMO-101, DEMO-103, DEMO-201 | `implemented` | test_mcp_fetch_shift, test_walkthrough_six_steps_and_needs_review | OK |
| `G01` | Read-Only входной шлюз | `#/architecture` | `SanitizedArtifactRefDTO → ReadOnlyViewDTO` | READONLY_SNAPSHOT_EXPOSED | G04 | DEMO-101, DEMO-103 | `partial` | test_stage01_security_boundaries | OK |
| `G02` | Двусторонний интерактивный шлюз | `#/collector` | `GatewayMessageDTO → GatewayReplyDTO` | INTERACTIVE_TURN_COMPLETED | C13, W20 | DEMO-101, DEMO-103 | `partial` | — (пробел привязки) | OK |
| `G03` | Выходной шлюз релизов | `#/platform` | `SkillReleaseDTO → PublishedBundleDTO` | RELEASE_PUBLISHED | C19, C20 | DEMO-101, DEMO-103 | `implemented` | test_walkthrough_six_steps_and_needs_review | OK |
| `G04` | Шлюз безопасности и фильтра ПДн | `#/architecture` | `RawTextDTO → SanitizedTextDTO` | PII_MASKED | — | DEMO-101, DEMO-103, DEMO-201 | `partial` | test_external_apply_requires_valid_api_key | OK |
| `X01` | Внешний REST API | `#/platform` | `ExternalApplyRequest + X-API-Key → ExternalResponseDTO` | EXTERNAL_API_CALLED | G03, X03 | DEMO-101, DEMO-201 | `implemented` | test_external_apply_requires_valid_api_key | OK |
| `X02` | MCP-шлюз JSON-RPC 2.0 | `#/platform` | `JSON-RPC tools/call → MCP Tool Result` | MCP_TOOL_CALLED | G03, X03 | DEMO-101, DEMO-103 | `implemented` | test_mcp_fetch_shift, test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `X03` | Учёт обращений (metering) | `#/platform` | `ApiCallLogDTO → UsageLogRow` | — | — | DEMO-101, DEMO-201 | `implemented` | test_external_apply_requires_valid_api_key, test_mcp_fetch_shift | OK |
| `X04` | Симулятор внешней LLM | `#/platform` | `PlaygroundRequest → PlaygroundComparisonDTO` | — | X01 | DEMO-101, DEMO-103, DEMO-201 | `mock` | test_multi_channel_extraction_and_multi_profile_lifecycle | OK |
| `T01` | Spotlight Демо-гид | `overlay:tour` | `TourScenarioId → OverlayStepUI` | — | W01, C20, X01 | DEMO-101, DEMO-103 | `implemented` | test_health_and_static_ui | OK |
| `T02` | Оркестратор прогона (6 шагов) | `#/walkthrough` | `WalkthroughStepRequest → WalkthroughStepResult` | CONFLICT_DETECTED, BITEMPORAL_CHECKED, SELF_CHECK_DONE, INTERVIEW_CAPTURED, SHIFT_PACKAGED, RELEASE_PUBLISHED | W01, C09, C15, C16, C19, X01, X02 | DEMO-101, DEMO-103 | `implemented` | test_walkthrough_six_steps_and_needs_review | OK |

## 3. Матрица направленных рёбер (88 связей producer → consumer)

| # | Producer | Consumer | Контракт | Событие | Проверка передачи данных |
|---:|---|---|---|---|---|
| 1 | `W03` | `W01` | `LegalDocumentListDTO → CaseQueryDTO / CaseAnswerUpdate` | `LEGAL_SOURCE_OPENED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 2 | `W09` | `W01` | `CalcResultDTO → CaseQueryDTO / CaseAnswerUpdate` | `CALCULATION_EXECUTED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 3 | `W12` | `W01` | `DOCX / Markdown → CaseQueryDTO / CaseAnswerUpdate` | `DOCUMENT_EXPORTED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 4 | `G04` | `W01` | `SanitizedTextDTO → CaseQueryDTO / CaseAnswerUpdate` | `PII_MASKED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 5 | `W01` | `W02` | `CaseDetailDTO / DOCX → SanitizedTextDTO` | `CASE_OPENED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 6 | `G04` | `W02` | `SanitizedTextDTO → SanitizedTextDTO` | `PII_MASKED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 7 | `W03` | `W04` | `LegalDocumentListDTO → ResearchTaskDTO` | `LEGAL_SOURCE_OPENED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 8 | `W05` | `W04` | `VerificationReportDTO → ResearchTaskDTO` | `REFERENCES_VERIFIED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 9 | `W03` | `W05` | `LegalDocumentListDTO → ReferenceListDTO` | `LEGAL_SOURCE_OPENED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 10 | `W03` | `W06` | `LegalDocumentListDTO → NewsFilterDTO` | `LEGAL_SOURCE_OPENED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 11 | `W07` | `W06` | `FactcheckVerdictDTO → NewsFilterDTO` | `factcheck.completed` | Реальная связь API/БД (Используется симуляция (mock)) |
| 12 | `W03` | `W07` | `LegalDocumentListDTO → ClaimCheckDTO` | `LEGAL_SOURCE_OPENED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 13 | `W05` | `W07` | `VerificationReportDTO → ClaimCheckDTO` | `REFERENCES_VERIFIED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 14 | `W03` | `W08` | `LegalDocumentListDTO → SimulateNlaRequest` | `LEGAL_SOURCE_OPENED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 15 | `C06` | `W08` | `ApplicabilityMatchDTO → SimulateNlaRequest` | `MATCH_COMPLETED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 16 | `W03` | `W10` | `LegalDocumentListDTO → GraphQueryDTO` | `LEGAL_SOURCE_OPENED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 17 | `C17` | `W10` | `GraphSnapshotDTO → GraphQueryDTO` | `GRAPH_UPDATED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 18 | `W01` | `W12` | `CaseDetailDTO / DOCX → CaseAnswerUpdate` | `CASE_EDITED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 19 | `G04` | `W12` | `SanitizedTextDTO → CaseAnswerUpdate` | `PII_MASKED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 20 | `G01` | `W13` | `ReadOnlyViewDTO → LibraryFilterDTO` | `READONLY_SNAPSHOT_EXPOSED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 21 | `W13` | `W14` | `MaterialListDTO → ReviseDocReq` | `MATERIAL_READ_PERMISSION_CHANGED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 22 | `C05` | `W14` | `PositionCandidateDTO → ReviseDocReq` | `CANDIDATE_EXTRACTED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 23 | `W04` | `W15` | `ResearchBriefDTO → FindingDTO` | `research.created` | Реальная связь API/БД (Синтетический локальный контракт) |
| 24 | `W13` | `W15` | `MaterialListDTO → FindingDTO` | `MATERIAL_READ_PERMISSION_CHANGED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 25 | `C16` | `W16` | `PositionDTO → SkillCompileRequest` | `POSITION_CONFIRMED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 26 | `C19` | `W16` | `SkillReleaseDTO → SkillCompileRequest` | `RELEASE_COMPILED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 27 | `G03` | `W16` | `PublishedBundleDTO → SkillCompileRequest` | `RELEASE_PUBLISHED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 28 | `W16` | `W17` | `SkillReleaseDTO → InstrVersionReq` | `SKILL_RELEASE_COMPILED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 29 | `W16` | `W18` | `SkillReleaseDTO → PlaygroundRequest` | `SKILL_RELEASE_COMPILED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 30 | `X04` | `W18` | `PlaygroundComparisonDTO → PlaygroundRequest` | `direct_dependency` | Реальная связь API/БД (Используется симуляция (mock)) |
| 31 | `G02` | `W19` | `GatewayReplyDTO → DialogMessageDTO` | `INTERACTIVE_TURN_COMPLETED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 32 | `G02` | `W20` | `GatewayReplyDTO → InterviewExtractRequest` | `INTERACTIVE_TURN_COMPLETED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 33 | `C15` | `W20` | `ShiftObjectDTO → InterviewExtractRequest` | `INTERVIEW_CAPTURED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 34 | `W19` | `W21` | `DialogThreadDTO → PolyphonyTurnReq` | `DIALOG_MESSAGE_POSTED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 35 | `C13` | `W22` | `QuestionQueueDTO → SurveyReq` | `QUESTION_QUEUED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 36 | `W16` | `W23` | `SkillReleaseDTO → FeedbackEntryReq` | `SKILL_RELEASE_COMPILED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 37 | `W03` | `W25` | `LegalDocumentListDTO → QuerySpecDTO` | `LEGAL_SOURCE_OPENED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 38 | `W03` | `W26` | `LegalDocumentListDTO → NpaDiffRequestDTO` | `LEGAL_SOURCE_OPENED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 39 | `W08` | `W26` | `PositionReviewFlagDTO → NpaDiffRequestDTO` | `CONFLICT_DETECTED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 40 | `G01` | `C01` | `ReadOnlyViewDTO → SourceDescriptorDTO` | `READONLY_SNAPSHOT_EXPOSED` | Реальная связь API/БД (Read-Only граница: источник не изменяется) |
| 41 | `G01` | `C02` | `ReadOnlyViewDTO → ObservationEventDTO` | `READONLY_SNAPSHOT_EXPOSED` | Реальная связь API/БД (Read-Only граница: источник не изменяется) |
| 42 | `C01` | `C02` | `SourceRegistryDTO → ObservationEventDTO` | `SOURCE_REGISTERED` | Реальная связь API/БД (Read-Only граница: источник не изменяется) |
| 43 | `C02` | `C03` | `ObservationAckDTO → RawArtifactDTO` | `OBSERVATION_CAPTURED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 44 | `G04` | `C03` | `SanitizedTextDTO → RawArtifactDTO` | `PII_MASKED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 45 | `C03` | `C04` | `NormalizedArtifactDTO → NormalizedArtifactDTO` | `ARTIFACT_NORMALIZED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 46 | `C02` | `C05` | `ObservationAckDTO → ExtractEditRequest` | `OBSERVATION_CAPTURED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 47 | `C05` | `C06` | `PositionCandidateDTO → PositionCandidateDTO` | `CANDIDATE_EXTRACTED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 48 | `C06` | `C07` | `ApplicabilityMatchDTO → ShiftObjectDTO` | `MATCH_COMPLETED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 49 | `C09` | `C07` | `BitemporalEventDTO → ShiftObjectDTO` | `BITEMPORAL_CHECKED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 50 | `W04` | `C08` | `ResearchBriefDTO → ShiftObjectDTO` | `research.created` | Реальная связь API/БД (Read-Only граница: источник не изменяется) |
| 51 | `C07` | `C08` | `DiagnosticPlanDTO → ShiftObjectDTO` | `SELF_CHECK_DONE` | Реальная связь API/БД (Read-Only граница: источник не изменяется) |
| 52 | `C05` | `C09` | `PositionCandidateDTO → BitemporalCheckDTO` | `CONFLICT_DETECTED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 53 | `C09` | `C10` | `BitemporalEventDTO → ShiftObjectDTO` | `BITEMPORAL_CHECKED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 54 | `C06` | `C11` | `ApplicabilityMatchDTO → ConflictPairDTO` | `MATCH_COMPLETED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 55 | `C11` | `C12` | `ConflictRecordDTO → ConflictRecordDTO` | `CONFLICT_DETECTED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 56 | `C07` | `C13` | `DiagnosticPlanDTO → DiagnosticPlanDTO` | `SELF_CHECK_DONE` | Реальная связь API/БД (Синтетический локальный контракт) |
| 57 | `G02` | `C14` | `GatewayReplyDTO → GatewayMessageDTO` | `INTERACTIVE_TURN_COMPLETED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 58 | `C13` | `C14` | `QuestionQueueDTO → GatewayMessageDTO` | `QUESTION_QUEUED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 59 | `C13` | `C15` | `QuestionQueueDTO → InterviewAnswerDTO` | `QUESTION_QUEUED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 60 | `C14` | `C15` | `GatewayReplyDTO → InterviewAnswerDTO` | `GATEWAY_MESSAGE_SENT` | Реальная связь API/БД (Синтетический локальный контракт) |
| 61 | `W20` | `C15` | `PositionCandidateDTO → InterviewAnswerDTO` | `INTERVIEW_CAPTURED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 62 | `C09` | `C16` | `BitemporalEventDTO → PositionStatusUpdate` | `BITEMPORAL_CHECKED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 63 | `C15` | `C16` | `ShiftObjectDTO → PositionStatusUpdate` | `INTERVIEW_CAPTURED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 64 | `C16` | `C17` | `PositionDTO → GraphUpdateDTO` | `SHIFT_PACKAGED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 65 | `C16` | `C18` | `PositionDTO → QualityCheckRequestDTO` | `SHIFT_PACKAGED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 66 | `C16` | `C19` | `PositionDTO → SkillCompileRequest` | `SHIFT_PACKAGED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 67 | `C16` | `C20` | `PositionDTO → ProfileId` | `POSITION_CONFIRMED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 68 | `C19` | `C20` | `SkillReleaseDTO → ProfileId` | `RELEASE_COMPILED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 69 | `G04` | `G01` | `SanitizedTextDTO → SanitizedArtifactRefDTO` | `PII_MASKED` | Реальная связь API/БД (Read-Only граница: источник не изменяется) |
| 70 | `C13` | `G02` | `QuestionQueueDTO → GatewayMessageDTO` | `QUESTION_QUEUED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 71 | `W20` | `G02` | `PositionCandidateDTO → GatewayMessageDTO` | `INTERVIEW_CAPTURED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 72 | `C19` | `G03` | `SkillReleaseDTO → SkillReleaseDTO` | `RELEASE_COMPILED` | Реальная связь API/БД (Read-Only граница: источник не изменяется) |
| 73 | `C20` | `G03` | `ProfileSnapshotDTO → SkillReleaseDTO` | `SNAPSHOT_BUILT` | Реальная связь API/БД (Read-Only граница: источник не изменяется) |
| 74 | `G03` | `X01` | `PublishedBundleDTO → ExternalApplyRequest + X-API-Key` | `RELEASE_PUBLISHED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 75 | `X03` | `X01` | `UsageLogRow → ExternalApplyRequest + X-API-Key` | `direct_dependency` | Реальная связь API/БД (Синтетический локальный контракт) |
| 76 | `G03` | `X02` | `PublishedBundleDTO → JSON-RPC tools/call` | `RELEASE_PUBLISHED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 77 | `X03` | `X02` | `UsageLogRow → JSON-RPC tools/call` | `direct_dependency` | Реальная связь API/БД (Синтетический локальный контракт) |
| 78 | `X01` | `X04` | `ExternalResponseDTO → PlaygroundRequest` | `EXTERNAL_API_CALLED` | Реальная связь API/БД (Используется симуляция (mock)) |
| 79 | `W01` | `T01` | `CaseDetailDTO / DOCX → TourScenarioId` | `CASE_OPENED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 80 | `C20` | `T01` | `ProfileSnapshotDTO → TourScenarioId` | `SNAPSHOT_BUILT` | Реальная связь API/БД (Синтетический локальный контракт) |
| 81 | `X01` | `T01` | `ExternalResponseDTO → TourScenarioId` | `EXTERNAL_API_CALLED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 82 | `W01` | `T02` | `CaseDetailDTO / DOCX → WalkthroughStepRequest` | `CASE_OPENED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 83 | `C09` | `T02` | `BitemporalEventDTO → WalkthroughStepRequest` | `BITEMPORAL_CHECKED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 84 | `C15` | `T02` | `ShiftObjectDTO → WalkthroughStepRequest` | `INTERVIEW_CAPTURED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 85 | `C16` | `T02` | `PositionDTO → WalkthroughStepRequest` | `POSITION_CONFIRMED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 86 | `C19` | `T02` | `SkillReleaseDTO → WalkthroughStepRequest` | `RELEASE_COMPILED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 87 | `X01` | `T02` | `ExternalResponseDTO → WalkthroughStepRequest` | `EXTERNAL_API_CALLED` | Реальная связь API/БД (Синтетический локальный контракт) |
| 88 | `X02` | `T02` | `MCP Tool Result → WalkthroughStepRequest` | `MCP_TOOL_CALLED` | Реальная связь API/БД (Синтетический локальный контракт) |

## 4. Проверка сквозных цепочек (`tests/test_stage08_acceptance.py`)

| Цепочка | Тест | Результат |
|---|---|---|
| Парсер/калькулятор → консультация (`W02`, `W09` → `W01`) | `test_e2e_parser_and_calculator_to_consultation` | OK |
| Новостник → фактчек → исследование (`W06` → `W07` → `W04`) | `test_e2e_news_to_factcheck_to_research` | OK |
| Мониторинг → исследование (`W08` → `W04`) | `test_e2e_monitoring_to_research_and_needs_review` | OK |
| Скилл → полигон → обратная связь (`W16`/`W17` → `W18` → `W23`) | `test_e2e_skill_playground_feedback` | OK |
| Безопасность: Read-Only 403, запрет черновика, `X-API-Key` 401, пауза наблюдения, изоляция | `test_e2e_security_boundaries_and_draft_isolation` | OK |
| Все 13 сценариев (50 шагов) и повторный сброс (`demo.synthetic_reset`) | `test_e2e_all_13_demo_scenarios_and_repeatable_reset` | OK |
| Миграции `001`–`008`, WAL/FK, реестр (56 узлов / 88 рёбер) | `test_migrations_registry_and_enriched_architecture_map` | OK |

## 5. Сверка старых инструментов и открытые пробелы
- **Повторно используются в стенде:** `FastAPI`, `SQLite WAL`, `MCP JSON-RPC 2.0`, `snowballstemmer` (RU), `Decimal`-калькулятор, `python-docx`, `difflib`, Spotlight-гид.
- **Открытые пробелы (не блокируют демонстрацию, зафиксированы в `ROADMAP.md`):**
  1. В `app/registry.py` не привязаны ссылки на тесты для 5 модулей (`W10`, `W13`, `W19`, `C14`, `G02`).
  2. `G04` (санитайзер ПДн) работает в режиме `partial`: в seed тексты уже обезличены; live-фильтр `zhkh_AI/src/privacy/sanitizer.py` ещё не подклюён.
  3. `MOCK-01`..`MOCK-12` симулируют алгоритмы (LLM, внешние порталы НПА, производственный календарь, фоновый watcher, голосовой ввод).
  4. Отдельный графический визуальный референс пользователем не передавался; сверка выполнена по `00_DESIGN_UX.md`.
  5. Незначительная косметическая деталь на `1366×768`: подпись вкладки `Сравнение: Базовый ИИ ↔ Правка эксперта` слегка обрезается по правому краю.

## 6. Итоговая браузерная проверка (реальный браузер)
- **1920×1080:** PASS — все 15 видимых элементов верхней панели без перекрытий (`Фактчекер` right=891.84 < `Демо v7` left=896.65; `Контекст ◫` right=1908 ≤ 1920). Карточка Spotlight целиком внутри экрана (шаг 1: `bottom=1062.4 ≤ 1080`; шаг 2: `1062.4`; шаг 3: `1061.9`), переходы `Далее →` и закрытие `×` работают. Плавающий чат `#collectorFab`/`#collectorDrawer` открывается и закрывается без поломки сетки. 0 ошибок консоли JS и сети.
- **1366×768:** PASS — все 13 видимых элементов верхней панели без перекрытий; `Контекст ◫` полностью в кадре (`right=1354.40 ≤ 1366`). Левая панель, центральный редактор, правая панель контекста и `#collectorFab` читаемы без горизонтального переполнения. 0 ошибок консоли JS.
- **Скриншоты-доказательства:** сохранены в артефактах браузерного прогона (`final_step_14.png`, `final_step_26.png`).

## 7. Комплект документации
Все 12 требуемых документов присутствуют в репозитории: `README.md`, `docs/ARCHITECTURE.md`, `docs/MODULE_REGISTRY.md`, `docs/CONTRACTS.md`, `docs/EVENTS.md`, `docs/DATA_MODEL.md`, `docs/DEMO_SCENARIOS.md`, `docs/DESIGN_SYSTEM.md`, `docs/MOCK_REGISTRY.md`, `docs/SECURITY_BOUNDARIES.md`, `docs/ACCEPTANCE_REPORT.md`, `docs/ROADMAP.md` (+ `reports/STAGE-08.md`).
