"""Reversible SQLite schema migrations for GigaLegal Demo 2026.

Keeps WAL mode and foreign keys enabled, tracks applied migrations in
`schema_migrations`, and supports rollback of stage migrations without
deleting user data.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass

from .contracts import utc_now_iso


@dataclass(frozen=True)
class Migration:
    version: str
    name: str
    up_sql: str
    down_sql: str

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.up_sql.encode("utf-8")).hexdigest()[:16]


MIGRATION_001_UP = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS profile (
    profile_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    domain TEXT NOT NULL,
    author_label TEXT NOT NULL,
    current_version TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workplace_case (
    case_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    sanitized_text TEXT NOT NULL,
    pii_findings_json TEXT NOT NULL,
    base_ai_answer TEXT NOT NULL,
    lawyer_answer TEXT NOT NULL,
    suggested_edit TEXT NOT NULL,
    references_json TEXT NOT NULL,
    calc_defaults_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'in_progress',
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS position (
    position_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    title TEXT NOT NULL,
    rule_text TEXT NOT NULL,
    legal_basis TEXT NOT NULL,
    all_terms_json TEXT NOT NULL,
    exclude_terms_json TEXT NOT NULL,
    status TEXT NOT NULL,
    temporal TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    source_channel TEXT NOT NULL DEFAULT 'baseline',
    source_case_id TEXT,
    diff_summary TEXT,
    review_reason TEXT,
    valid_time TEXT,
    recorded_time TEXT,
    claim TEXT,
    ground TEXT,
    warrant TEXT,
    rebuttal TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS shift_object (
    shift_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    case_id TEXT,
    title TEXT NOT NULL,
    shift_kind TEXT NOT NULL,
    valid_time TEXT NOT NULL,
    recorded_time TEXT NOT NULL,
    claim TEXT NOT NULL,
    ground TEXT NOT NULL,
    warrant TEXT NOT NULL,
    rebuttal TEXT NOT NULL,
    diagnostic_questions_json TEXT NOT NULL,
    interrupt_decision TEXT NOT NULL,
    affected_nodes_count INTEGER NOT NULL DEFAULT 0,
    linked_position_ids_json TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    summary TEXT,
    interview_answer TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS position_event (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL,
    position_id TEXT,
    event_type TEXT NOT NULL,
    valid_time TEXT,
    recorded_time TEXT,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS skill_release (
    release_id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id TEXT NOT NULL,
    version TEXT NOT NULL,
    position_count INTEGER NOT NULL,
    token_estimate INTEGER NOT NULL,
    skill_markdown TEXT NOT NULL,
    changelog TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS audit_event (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    action TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS api_usage_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_name TEXT NOT NULL,
    transport TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    profile_id TEXT NOT NULL,
    profile_version TEXT NOT NULL,
    matched_positions_json TEXT NOT NULL,
    query_text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

MIGRATION_002_UP = """
CREATE TABLE IF NOT EXISTS domain_event (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    type TEXT NOT NULL,
    schema_version TEXT NOT NULL DEFAULT '1.0',
    occurred_at TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    producer TEXT NOT NULL,
    actor_id TEXT NOT NULL DEFAULT 'system',
    object_type TEXT NOT NULL,
    object_id TEXT NOT NULL,
    correlation_id TEXT NOT NULL,
    causation_id TEXT,
    payload_json TEXT NOT NULL,
    demo_flag INTEGER NOT NULL DEFAULT 1,
    idempotency_key TEXT UNIQUE
);

CREATE INDEX IF NOT EXISTS idx_domain_event_type ON domain_event(type);
CREATE INDEX IF NOT EXISTS idx_domain_event_corr ON domain_event(correlation_id);
CREATE INDEX IF NOT EXISTS idx_domain_event_object ON domain_event(object_type, object_id);

CREATE TABLE IF NOT EXISTS event_dispatch_log (
    dispatch_id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL,
    handler_id TEXT NOT NULL,
    handler_mode TEXT NOT NULL,
    status TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 1,
    last_error TEXT,
    output_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(event_id, handler_id),
    FOREIGN KEY (event_id) REFERENCES domain_event(event_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS demo_synthetic_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

INSERT OR IGNORE INTO demo_synthetic_meta (key, value, updated_at)
VALUES
    ('dataset_kind', 'synthetic_demo_only', datetime('now')),
    ('architecture_stage', 'STAGE-01', datetime('now')),
    ('client_archives_connected', 'false', datetime('now'));
"""

MIGRATION_002_DOWN = """
DROP TABLE IF EXISTS event_dispatch_log;
DROP TABLE IF EXISTS domain_event;
DROP TABLE IF EXISTS demo_synthetic_meta;
"""

MIGRATION_003_UP = """
-- W01: Answer versions and feedback
CREATE TABLE IF NOT EXISTS case_answer_version (
    version_id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    version_no INTEGER NOT NULL,
    answer_text TEXT NOT NULL,
    author TEXT NOT NULL DEFAULT 'author-demo',
    change_note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES workplace_case(case_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS case_feedback (
    feedback_id TEXT PRIMARY KEY,
    case_id TEXT,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    source TEXT NOT NULL,
    comment TEXT NOT NULL,
    reaction TEXT NOT NULL DEFAULT 'recorded',
    created_at TEXT NOT NULL
);

-- W02: Situation parser (10 levels)
CREATE TABLE IF NOT EXISTS situation_parse (
    parse_id TEXT PRIMARY KEY,
    case_id TEXT,
    input_text TEXT NOT NULL,
    levels_json TEXT NOT NULL,
    gaps_json TEXT NOT NULL,
    alternatives_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- W03 / W26: Synthetic legal base corpus & editions
CREATE TABLE IF NOT EXISTS legal_document (
    doc_id TEXT PRIMARY KEY,
    category TEXT NOT NULL,      -- norm | practice | clarification | author
    ref_code TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL,        -- active | amended | synthetic_demo
    edition_date TEXT NOT NULL,
    previous_text TEXT,
    body_text TEXT NOT NULL,
    synthetic_flag INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);

-- W04: Research tasks
CREATE TABLE IF NOT EXISTS research_task (
    task_id TEXT PRIMARY KEY,
    case_id TEXT,
    source_type TEXT NOT NULL,   -- manual | parser | factcheck | law_change
    source_id TEXT,
    problem TEXT NOT NULL,
    hypotheses_json TEXT NOT NULL,
    evidence_json TEXT NOT NULL,
    alternatives_json TEXT NOT NULL,
    conclusion TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- W05: Verification reports
CREATE TABLE IF NOT EXISTS verification_report (
    report_id TEXT PRIMARY KEY,
    case_id TEXT,
    references_json TEXT NOT NULL,
    overall_status TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'mock',
    summary TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- W06: News feed with deduplication & clustering
CREATE TABLE IF NOT EXISTS news_article (
    article_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    content_hash TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    source_name TEXT NOT NULL,
    branch TEXT NOT NULL,
    cluster_key TEXT NOT NULL,
    importance TEXT NOT NULL,
    published_at TEXT NOT NULL,
    summary TEXT NOT NULL,
    claim_to_check TEXT,
    linked_case_id TEXT,
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT NOT NULL
);

-- W07: Factcheck reports
CREATE TABLE IF NOT EXISTS factcheck_report (
    factcheck_id TEXT PRIMARY KEY,
    article_id TEXT,
    material_title TEXT NOT NULL,
    version_no INTEGER NOT NULL DEFAULT 1,
    verdict TEXT NOT NULL,
    claims_json TEXT NOT NULL,
    primary_sources_json TEXT NOT NULL,
    independence_note TEXT NOT NULL,
    evidence_json TEXT NOT NULL,
    counter_evidence_json TEXT NOT NULL,
    hypotheses_json TEXT NOT NULL,
    conclusion TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'mock',
    created_at TEXT NOT NULL
);

-- W08: Law monitoring changes
CREATE TABLE IF NOT EXISTS law_change (
    change_id TEXT PRIMARY KEY,
    doc_id TEXT,
    title TEXT NOT NULL,
    effective_date TEXT NOT NULL,
    transitional_note TEXT NOT NULL,
    linked_case_ids_json TEXT NOT NULL,
    linked_position_ids_json TEXT NOT NULL,
    linked_skill_ids_json TEXT NOT NULL,
    research_task_id TEXT,
    status TEXT NOT NULL DEFAULT 'flagged',
    created_at TEXT NOT NULL
);

-- W09: Calculator run history
CREATE TABLE IF NOT EXISTS calc_run (
    run_id TEXT PRIMARY KEY,
    case_id TEXT,
    calc_type TEXT NOT NULL,
    algorithm_version TEXT NOT NULL,
    mode TEXT NOT NULL,          -- real | mock
    input_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    explanation TEXT NOT NULL,
    source_note TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- W10: Graphs (5 types)
CREATE TABLE IF NOT EXISTS graph_node (
    node_id TEXT PRIMARY KEY,
    graph_type TEXT NOT NULL,    -- historical | normative | relations | positions | contradictions
    label TEXT NOT NULL,
    kind TEXT NOT NULL,
    time_tag TEXT,
    source_ref TEXT,
    meta_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS graph_edge (
    edge_id TEXT PRIMARY KEY,
    graph_type TEXT NOT NULL,
    from_node TEXT NOT NULL,
    to_node TEXT NOT NULL,
    relation_label TEXT NOT NULL,
    time_tag TEXT,
    source_ref TEXT,
    FOREIGN KEY (from_node) REFERENCES graph_node(node_id) ON DELETE CASCADE,
    FOREIGN KEY (to_node) REFERENCES graph_node(node_id) ON DELETE CASCADE
);

-- W11: Text buffer runs
CREATE TABLE IF NOT EXISTS buffer_run (
    buffer_id TEXT PRIMARY KEY,
    profile_name TEXT NOT NULL,
    original_text TEXT NOT NULL,
    cleaned_text TEXT NOT NULL,
    diff_text TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- W12 / W13 / W14: Documents & library materials
CREATE TABLE IF NOT EXISTS workspace_document (
    doc_id TEXT PRIMARY KEY,
    doc_kind TEXT NOT NULL,      -- document | article | note | workshop
    title TEXT NOT NULL,
    provenance TEXT NOT NULL,
    author TEXT NOT NULL,
    version_no INTEGER NOT NULL DEFAULT 1,
    body_text TEXT NOT NULL,
    links_json TEXT NOT NULL DEFAULT '[]',
    collector_allowed INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- W15: Findings
CREATE TABLE IF NOT EXISTS workspace_finding (
    finding_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    provenance TEXT NOT NULL,
    author TEXT NOT NULL,
    body_text TEXT NOT NULL,
    links_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);

-- W24: Reference directories
CREATE TABLE IF NOT EXISTS reference_directory (
    entry_id TEXT PRIMARY KEY,
    directory_type TEXT NOT NULL, -- calendar | rate | deadline
    code TEXT NOT NULL,
    label TEXT NOT NULL,
    value TEXT NOT NULL,
    effective_from TEXT NOT NULL,
    effective_to TEXT,
    source_note TEXT NOT NULL
);
"""

MIGRATION_003_DOWN = """
DROP TABLE IF EXISTS reference_directory;
DROP TABLE IF EXISTS workspace_finding;
DROP TABLE IF EXISTS workspace_document;
DROP TABLE IF EXISTS buffer_run;
DROP TABLE IF EXISTS graph_edge;
DROP TABLE IF EXISTS graph_node;
DROP TABLE IF EXISTS calc_run;
DROP TABLE IF EXISTS law_change;
DROP TABLE IF EXISTS factcheck_report;
DROP TABLE IF EXISTS news_article;
DROP TABLE IF EXISTS verification_report;
DROP TABLE IF EXISTS research_task;
DROP TABLE IF EXISTS legal_document;
DROP TABLE IF EXISTS situation_parse;
DROP TABLE IF EXISTS case_feedback;
DROP TABLE IF EXISTS case_answer_version;
"""

MIGRATION_004_UP = """
-- W14 deepened: document revision history (content vs technical changes)
CREATE TABLE IF NOT EXISTS document_revision (
    rev_id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id TEXT NOT NULL,
    version_no INTEGER NOT NULL,
    change_kind TEXT NOT NULL,        -- substantive | technical
    change_summary TEXT NOT NULL,
    author TEXT NOT NULL,
    body_text TEXT NOT NULL,
    linked_sources_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);

-- W16 / W17: Skills & Prompts workshop
CREATE TABLE IF NOT EXISTS instruction_item (
    item_id TEXT PRIMARY KEY,
    item_kind TEXT NOT NULL,          -- skill | prompt
    title TEXT NOT NULL,
    purpose TEXT NOT NULL,
    provenance TEXT NOT NULL,         -- author | ai | snapshot
    approved_version_no INTEGER,
    collector_allowed INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS instruction_version (
    ver_id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id TEXT NOT NULL,
    version_no INTEGER NOT NULL,
    status TEXT NOT NULL,             -- draft | approved | archived
    structure_note TEXT NOT NULL,
    body_text TEXT NOT NULL,
    provenance TEXT NOT NULL,         -- author | ai | snapshot
    author TEXT NOT NULL,
    diff_text TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (item_id) REFERENCES instruction_item(item_id) ON DELETE CASCADE
);

-- W18: Playground A/B tests between two instruction versions
CREATE TABLE IF NOT EXISTS playground_run (
    run_id TEXT PRIMARY KEY,
    item_id TEXT NOT NULL,
    question TEXT NOT NULL,
    version_a INTEGER NOT NULL,
    version_b INTEGER NOT NULL,
    output_a TEXT NOT NULL,
    output_b TEXT NOT NULL,
    criteria_json TEXT NOT NULL,
    lawyer_score TEXT,
    remarks TEXT NOT NULL DEFAULT '',
    mode TEXT NOT NULL DEFAULT 'mock',
    created_at TEXT NOT NULL
);

-- W23: Multi-source feedback loop
CREATE TABLE IF NOT EXISTS feedback_entry (
    fb_id TEXT PRIMARY KEY,
    source_role TEXT NOT NULL,        -- client | colleague | editor | reader | lawyer_to_ai
    target_type TEXT NOT NULL,        -- skill | prompt | position | document | case
    target_id TEXT NOT NULL,
    comment TEXT NOT NULL,
    reaction TEXT NOT NULL,           -- accepted | rejected | research | fix | instruction_change | position_change
    created_at TEXT NOT NULL
);

-- W19: Dialogs (text / voice mock)
CREATE TABLE IF NOT EXISTS dialog_thread (
    thread_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    collector_allowed INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dialog_message (
    msg_id INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id TEXT NOT NULL,
    sender_role TEXT NOT NULL,        -- author | ai_assistant | collector
    is_ai INTEGER NOT NULL DEFAULT 0,
    modality TEXT NOT NULL DEFAULT 'text', -- text | voice_mock
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (thread_id) REFERENCES dialog_thread(thread_id) ON DELETE CASCADE
);

-- W20: Structured interviews
CREATE TABLE IF NOT EXISTS interview_session (
    session_id TEXT PRIMARY KEY,
    interview_kind TEXT NOT NULL,     -- primary | thematic | clarifying | conflict | shift | methodology
    question_text TEXT NOT NULL,
    question_basis TEXT NOT NULL,
    sources_json TEXT NOT NULL DEFAULT '[]',
    author_answer TEXT NOT NULL DEFAULT '',
    clarification TEXT NOT NULL DEFAULT '',
    interpretation TEXT NOT NULL DEFAULT '',
    correction TEXT NOT NULL DEFAULT '',
    confirmed INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'open', -- open | completed
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- W22: Surveys (explicitly do not replace archival research)
CREATE TABLE IF NOT EXISTS survey_response (
    survey_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    specialization TEXT NOT NULL,
    history_note TEXT NOT NULL,
    gaps_json TEXT NOT NULL DEFAULT '[]',
    replaces_archive INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

-- W21: Polyphony (multi-role discussion)
CREATE TABLE IF NOT EXISTS polyphony_session (
    session_id TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    collector_mode TEXT NOT NULL,     -- observer | participant
    status TEXT NOT NULL DEFAULT 'active', -- active | paused | completed
    roles_json TEXT NOT NULL,
    saved_arguments_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS polyphony_turn (
    turn_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    turn_order INTEGER NOT NULL,
    speaker_id TEXT NOT NULL,
    speaker_role TEXT NOT NULL,
    is_ai INTEGER NOT NULL,
    addressed_to TEXT NOT NULL DEFAULT 'all',
    modality TEXT NOT NULL DEFAULT 'text', -- text | voice_mock
    voice_profile TEXT NOT NULL DEFAULT 'neutral',
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES polyphony_session(session_id) ON DELETE CASCADE
);
"""

MIGRATION_004_DOWN = """
DROP TABLE IF EXISTS polyphony_turn;
DROP TABLE IF EXISTS polyphony_session;
DROP TABLE IF EXISTS survey_response;
DROP TABLE IF EXISTS interview_session;
DROP TABLE IF EXISTS dialog_message;
DROP TABLE IF EXISTS dialog_thread;
DROP TABLE IF EXISTS feedback_entry;
DROP TABLE IF EXISTS playground_run;
DROP TABLE IF EXISTS instruction_version;
DROP TABLE IF EXISTS instruction_item;
DROP TABLE IF EXISTS document_revision;
"""

MIGRATION_005_UP = """
CREATE TABLE IF NOT EXISTS collector_source (
    source_id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    origin_module TEXT NOT NULL,
    author_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    version TEXT NOT NULL DEFAULT '1',
    content_ref TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    permissions TEXT NOT NULL DEFAULT 'readonly',
    sensitivity TEXT NOT NULL DEFAULT 'synthetic_demo',
    provenance TEXT NOT NULL,
    demo_flag INTEGER NOT NULL DEFAULT 1,
    enabled INTEGER NOT NULL DEFAULT 1,
    raw_preview TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'discovered'
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_collector_source_dedup
    ON collector_source(origin_module, content_ref, content_hash);

CREATE TABLE IF NOT EXISTS collector_observation (
    observation_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    normalized_text TEXT NOT NULL,
    classification TEXT NOT NULL,
    group_key TEXT NOT NULL,
    significance REAL NOT NULL DEFAULT 0.5,
    queue_status TEXT NOT NULL DEFAULT 'queued',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (source_id) REFERENCES collector_source(source_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS collector_knowledge (
    knowledge_id TEXT PRIMARY KEY,
    observation_id TEXT NOT NULL,
    source_id TEXT NOT NULL,
    unit_kind TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    conditions_json TEXT NOT NULL DEFAULT '[]',
    matched_position_ids_json TEXT NOT NULL DEFAULT '[]',
    match_context TEXT NOT NULL DEFAULT '',
    confirmation_status TEXT NOT NULL DEFAULT 'unconfirmed',
    created_at TEXT NOT NULL,
    FOREIGN KEY (observation_id) REFERENCES collector_observation(observation_id) ON DELETE CASCADE,
    FOREIGN KEY (source_id) REFERENCES collector_source(source_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS collector_event (
    event_id TEXT PRIMARY KEY,
    event_kind TEXT NOT NULL,
    source_id TEXT NOT NULL,
    knowledge_id TEXT,
    shift_id TEXT,
    profile_id TEXT NOT NULL,
    summary TEXT NOT NULL,
    significance REAL NOT NULL DEFAULT 0.5,
    status TEXT NOT NULL DEFAULT 'detected',
    valid_time TEXT,
    recorded_time TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (source_id) REFERENCES collector_source(source_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS collector_research (
    research_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    profile_id TEXT NOT NULL,
    title TEXT NOT NULL,
    sources_json TEXT NOT NULL DEFAULT '[]',
    facts_json TEXT NOT NULL DEFAULT '[]',
    norms_json TEXT NOT NULL DEFAULT '[]',
    practice_json TEXT NOT NULL DEFAULT '[]',
    interim_positions_json TEXT NOT NULL DEFAULT '[]',
    alt_causes_json TEXT NOT NULL DEFAULT '[]',
    evidence_json TEXT NOT NULL DEFAULT '[]',
    primary_cause TEXT NOT NULL DEFAULT 'insufficient_data',
    status TEXT NOT NULL DEFAULT 'started',
    prototype_mode TEXT NOT NULL DEFAULT 'methodology_mock',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES collector_event(event_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS collector_hypothesis (
    hypothesis_id TEXT PRIMARY KEY,
    research_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    statement TEXT NOT NULL,
    cause_kind TEXT NOT NULL,
    evidence_for_json TEXT NOT NULL DEFAULT '[]',
    evidence_against_json TEXT NOT NULL DEFAULT '[]',
    alternatives_json TEXT NOT NULL DEFAULT '[]',
    history_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'proposed',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (research_id) REFERENCES collector_research(research_id) ON DELETE CASCADE,
    FOREIGN KEY (event_id) REFERENCES collector_event(event_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS collector_question (
    question_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    event_id TEXT,
    research_id TEXT,
    hypothesis_id TEXT,
    question_text TEXT NOT NULL,
    basis TEXT NOT NULL,
    sources_json TEXT NOT NULL DEFAULT '[]',
    priority TEXT NOT NULL DEFAULT 'medium',
    answer_text TEXT,
    result_summary TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL,
    answered_at TEXT
);

CREATE TABLE IF NOT EXISTS collector_chat_message (
    message_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    sender TEXT NOT NULL,
    content TEXT NOT NULL,
    modality TEXT NOT NULL DEFAULT 'text',
    intervention_level TEXT NOT NULL DEFAULT 'queue',
    research_id TEXT,
    event_id TEXT,
    question_id TEXT,
    initiated_by TEXT NOT NULL DEFAULT 'author',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS collector_settings (
    profile_id TEXT PRIMARY KEY,
    paused INTEGER NOT NULL DEFAULT 0,
    intervention_level TEXT NOT NULL DEFAULT 'queue',
    auto_open INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS collector_quality_report (
    report_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    checked_sources INTEGER NOT NULL DEFAULT 0,
    duplicates_prevented INTEGER NOT NULL DEFAULT 0,
    unconfirmed_blocked INTEGER NOT NULL DEFAULT 0,
    readonly_violations_blocked INTEGER NOT NULL DEFAULT 0,
    open_contradictions INTEGER NOT NULL DEFAULT 0,
    open_questions INTEGER NOT NULL DEFAULT 0,
    score REAL NOT NULL DEFAULT 1.0,
    findings_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);
"""

MIGRATION_005_DOWN = """
DROP TABLE IF EXISTS collector_quality_report;
DROP TABLE IF EXISTS collector_settings;
DROP TABLE IF EXISTS collector_chat_message;
DROP TABLE IF EXISTS collector_question;
DROP TABLE IF EXISTS collector_hypothesis;
DROP TABLE IF EXISTS collector_research;
DROP TABLE IF EXISTS collector_event;
DROP TABLE IF EXISTS collector_knowledge;
DROP TABLE IF EXISTS collector_observation;
DROP INDEX IF EXISTS idx_collector_source_dedup;
DROP TABLE IF EXISTS collector_source;
"""

MIGRATION_006_UP = """
-- Stage 05: Professional Profile, History & 5 Graphs (C16-C20 completed)

CREATE TABLE IF NOT EXISTS profile_init_task (
    task_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    phase_order INTEGER NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- pending | running | waiting_author | completed
    parallel_group TEXT NOT NULL DEFAULT 'parallel',
    blocks_lawyer_work INTEGER NOT NULL DEFAULT 0,
    source_count INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profile_source_coverage (
    coverage_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    source_type TEXT NOT NULL,
    connected_count INTEGER NOT NULL DEFAULT 0,
    indexed_count INTEGER NOT NULL DEFAULT 0,
    extracted_count INTEGER NOT NULL DEFAULT 0,
    reviewed_count INTEGER NOT NULL DEFAULT 0,
    skipped_count INTEGER NOT NULL DEFAULT 0,
    note TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL,
    UNIQUE(profile_id, source_type)
);

CREATE TABLE IF NOT EXISTS profile_object (
    object_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    canonical_key TEXT NOT NULL UNIQUE,
    object_kind TEXT NOT NULL,          -- knowledge | position | principle | method | operation | diagnostic | worldview | event | history_entry
    domain_area TEXT NOT NULL DEFAULT 'zhkh_civil',
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    -- Strictly separated origin, confirmation, and actuality fields
    origin_kind TEXT NOT NULL,          -- author_statement | reconstruction | hypothesis | ai_proposal | joint_result | instruction
    confirmation_status TEXT NOT NULL,  -- unconfirmed | confirmed | rejected | revised | deferred
    actuality_status TEXT NOT NULL,     -- current | historical | superseded | under_review
    author_disclosed INTEGER NOT NULL DEFAULT 0, -- used for worldview foundations
    -- 8-field temporal model (first_observed_at != emerged_at)
    source_created_at TEXT,
    first_observed_at TEXT NOT NULL,
    emerged_at TEXT,                    -- NULL unless emergence date is evidenced
    law_effective_at TEXT,
    observed_at TEXT NOT NULL,
    author_confirmed_at TEXT,
    recorded_at TEXT NOT NULL,
    superseded_at TEXT,
    -- Versioning (continuous single profile model)
    current_version INTEGER NOT NULL DEFAULT 1,
    source_ref TEXT,
    ai_comparison_json TEXT NOT NULL DEFAULT '{}',
    alt_causes_json TEXT NOT NULL DEFAULT '[]',
    linked_position_id TEXT,
    linked_shift_id TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE INDEX IF NOT EXISTS idx_profile_object_kind ON profile_object(profile_id, object_kind);
CREATE INDEX IF NOT EXISTS idx_profile_object_status ON profile_object(confirmation_status, actuality_status);

CREATE TABLE IF NOT EXISTS profile_object_version (
    version_id INTEGER PRIMARY KEY AUTOINCREMENT,
    object_id TEXT NOT NULL,
    version_no INTEGER NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    origin_kind TEXT NOT NULL,
    confirmation_status TEXT NOT NULL,
    actuality_status TEXT NOT NULL,
    change_reason TEXT NOT NULL,
    cause_kind TEXT NOT NULL DEFAULT 'insufficient_data',
    alt_causes_json TEXT NOT NULL DEFAULT '[]',
    source_ref TEXT,
    author_confirmed_by TEXT,
    law_effective_at TEXT,
    recorded_at TEXT NOT NULL,
    author_confirmed_at TEXT,
    superseded_at TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(object_id, version_no),
    FOREIGN KEY (object_id) REFERENCES profile_object(object_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS profile_snapshot (
    snapshot_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    version_label TEXT NOT NULL,
    snapshot_kind TEXT NOT NULL,        -- initial_confirmed | incremental_release
    title TEXT NOT NULL,
    changelog TEXT NOT NULL,
    confirmed_object_count INTEGER NOT NULL DEFAULT 0,
    unconfirmed_excluded_count INTEGER NOT NULL DEFAULT 0,
    object_versions_json TEXT NOT NULL DEFAULT '{}',
    coverage_summary_json TEXT NOT NULL DEFAULT '{}',
    absolute_completeness_pct REAL,     -- Always NULL by design: never fabricate completeness %
    released_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(profile_id, version_label),
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS profile_graph_node (
    node_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    graph_kind TEXT NOT NULL,           -- sources | positions | principles | methods_operations | history
    node_kind TEXT NOT NULL,
    label TEXT NOT NULL,
    domain_area TEXT NOT NULL DEFAULT 'zhkh_civil',
    ref_object_id TEXT,
    origin_kind TEXT NOT NULL,
    status TEXT NOT NULL,
    valid_time TEXT,
    recorded_at TEXT NOT NULL,
    source_ref TEXT,
    meta_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE INDEX IF NOT EXISTS idx_profile_graph_node_kind ON profile_graph_node(profile_id, graph_kind);

CREATE TABLE IF NOT EXISTS profile_graph_edge (
    edge_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    graph_kind TEXT NOT NULL,           -- sources | positions | principles | methods_operations | history
    source_node_id TEXT NOT NULL,
    target_node_id TEXT NOT NULL,
    edge_kind TEXT NOT NULL,            -- concrete_to_general | general_to_concrete | cross_domain | version_of | evidenced_by | derived_from | contradicts | applies_principle | uses_method | caused_by
    label TEXT NOT NULL,
    origin_kind TEXT NOT NULL,
    status TEXT NOT NULL,
    valid_time TEXT,
    recorded_at TEXT NOT NULL,
    source_ref TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id),
    FOREIGN KEY (source_node_id) REFERENCES profile_graph_node(node_id) ON DELETE CASCADE,
    FOREIGN KEY (target_node_id) REFERENCES profile_graph_node(node_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_profile_graph_edge_kind ON profile_graph_edge(profile_id, graph_kind);
"""

MIGRATION_006_DOWN = """
DROP INDEX IF EXISTS idx_profile_graph_edge_kind;
DROP TABLE IF EXISTS profile_graph_edge;
DROP INDEX IF EXISTS idx_profile_graph_node_kind;
DROP TABLE IF EXISTS profile_graph_node;
DROP TABLE IF EXISTS profile_snapshot;
DROP TABLE IF EXISTS profile_object_version;
DROP INDEX IF EXISTS idx_profile_object_status;
DROP INDEX IF EXISTS idx_profile_object_kind;
DROP TABLE IF EXISTS profile_object;
DROP TABLE IF EXISTS profile_source_coverage;
DROP TABLE IF EXISTS profile_init_task;
"""

MIGRATION_007_UP = """
CREATE TABLE IF NOT EXISTS expert_package (
    package_id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    product_kind TEXT NOT NULL,
    title TEXT NOT NULL,
    author_label TEXT NOT NULL,
    version TEXT NOT NULL,
    domain_scope TEXT NOT NULL,
    selected_position_ids_json TEXT NOT NULL,
    selected_principle_ids_json TEXT NOT NULL,
    selected_method_ids_json TEXT NOT NULL,
    conditions_json TEXT NOT NULL,
    limitations_json TEXT NOT NULL,
    provenance_json TEXT NOT NULL,
    permissions_json TEXT NOT NULL,
    status TEXT NOT NULL,
    confirmation_check_passed INTEGER NOT NULL DEFAULT 0,
    actuality_check_passed INTEGER NOT NULL DEFAULT 0,
    conditions_check_passed INTEGER NOT NULL DEFAULT 0,
    client_facts_excluded INTEGER NOT NULL DEFAULT 1,
    privacy_check_passed INTEGER NOT NULL DEFAULT 0,
    privacy_report_json TEXT NOT NULL DEFAULT '{}',
    compiled_markdown TEXT NOT NULL DEFAULT '',
    checksum TEXT NOT NULL,
    approved_by TEXT,
    approved_at TEXT,
    published_at TEXT,
    parent_package_id TEXT,
    changelog TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (profile_id) REFERENCES profile(profile_id)
);

CREATE TABLE IF NOT EXISTS external_request_log (
    request_id TEXT PRIMARY KEY,
    transport TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    client_name TEXT NOT NULL,
    package_id TEXT,
    package_version TEXT,
    query_text TEXT NOT NULL,
    base_answer TEXT NOT NULL DEFAULT '',
    refined_answer TEXT NOT NULL DEFAULT '',
    used_elements_json TEXT NOT NULL DEFAULT '[]',
    http_status INTEGER NOT NULL DEFAULT 200,
    blocked_reason TEXT,
    is_synthetic_comparison INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS external_feedback_submission (
    feedback_id TEXT PRIMARY KEY,
    request_id TEXT,
    package_id TEXT,
    package_version TEXT,
    client_label TEXT NOT NULL,
    kind TEXT NOT NULL,
    sanitized_text TEXT NOT NULL,
    pii_redacted INTEGER NOT NULL DEFAULT 0,
    routed_to_gateway TEXT NOT NULL DEFAULT 'G01_READONLY_IN',
    status TEXT NOT NULL DEFAULT 'queued_for_author',
    created_at TEXT NOT NULL
);
"""

MIGRATION_007_DOWN = """
DROP TABLE IF EXISTS external_feedback_submission;
DROP TABLE IF EXISTS external_request_log;
DROP TABLE IF EXISTS expert_package;
"""

MIGRATION_008_UP = """
CREATE TABLE IF NOT EXISTS demo_scenario (
    scenario_id TEXT PRIMARY KEY,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'scenario', -- overview | scenario
    duration_sec INTEGER NOT NULL DEFAULT 180,
    seed_key TEXT NOT NULL DEFAULT 'gigalegal-demo-2026-v2',
    is_mock INTEGER NOT NULL DEFAULT 0,
    step_count INTEGER NOT NULL DEFAULT 0,
    linked_ids_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'ready',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS demo_step (
    step_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    step_order INTEGER NOT NULL,
    route TEXT NOT NULL,
    screen TEXT NOT NULL,
    tab TEXT,
    target_id TEXT NOT NULL,
    title TEXT NOT NULL,
    explanation TEXT NOT NULL,
    action_kind TEXT NOT NULL DEFAULT 'emit_event',
    action_payload_json TEXT NOT NULL DEFAULT '{}',
    expected_event TEXT NOT NULL,
    expected_state TEXT NOT NULL,
    duration_ms INTEGER NOT NULL DEFAULT 4000,
    transition_condition TEXT NOT NULL DEFAULT 'auto_timer',
    is_mock INTEGER NOT NULL DEFAULT 0,
    linked_ids_json TEXT NOT NULL DEFAULT '[]',
    UNIQUE(scenario_id, step_order),
    FOREIGN KEY (scenario_id) REFERENCES demo_scenario(scenario_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS demo_run (
    run_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    seed_key TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'manual', -- manual | auto
    status TEXT NOT NULL DEFAULT 'running', -- running | paused | completed | error | exited
    current_step_order INTEGER NOT NULL DEFAULT 1,
    total_steps INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    finished_at TEXT,
    error_message TEXT,
    FOREIGN KEY (scenario_id) REFERENCES demo_scenario(scenario_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS demo_run_step_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    step_id TEXT NOT NULL,
    step_order INTEGER NOT NULL,
    target_id TEXT NOT NULL,
    target_found INTEGER NOT NULL DEFAULT 1,
    event_id TEXT,
    emitted_event_type TEXT,
    action_result_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'ok', -- ok | missing_target | error
    error_detail TEXT,
    executed_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES demo_run(run_id) ON DELETE CASCADE,
    FOREIGN KEY (step_id) REFERENCES demo_step(step_id) ON DELETE CASCADE
);
"""

MIGRATION_008_DOWN = """
DROP TABLE IF EXISTS demo_run_step_log;
DROP TABLE IF EXISTS demo_run;
DROP TABLE IF EXISTS demo_step;
DROP TABLE IF EXISTS demo_scenario;
"""

MIGRATIONS: list[Migration] = [
    Migration(
        version="001",
        name="baseline_schema",
        up_sql=MIGRATION_001_UP,
        down_sql="-- Baseline schema rollback is intentionally disabled to protect core demo tables.",
    ),
    Migration(
        version="002",
        name="event_bus_and_governance",
        up_sql=MIGRATION_002_UP,
        down_sql=MIGRATION_002_DOWN,
    ),
    Migration(
        version="003",
        name="workplace_modules",
        up_sql=MIGRATION_003_UP,
        down_sql=MIGRATION_003_DOWN,
    ),
    Migration(
        version="004",
        name="intellectual_workspace",
        up_sql=MIGRATION_004_UP,
        down_sql=MIGRATION_004_DOWN,
    ),
    Migration(
        version="005",
        name="collector_gateway",
        up_sql=MIGRATION_005_UP,
        down_sql=MIGRATION_005_DOWN,
    ),
    Migration(
        version="006",
        name="professional_profile",
        up_sql=MIGRATION_006_UP,
        down_sql=MIGRATION_006_DOWN,
    ),
    Migration(
        version="007",
        name="output_gateway",
        up_sql=MIGRATION_007_UP,
        down_sql=MIGRATION_007_DOWN,
    ),
    Migration(
        version="008",
        name="demo_engine",
        up_sql=MIGRATION_008_UP,
        down_sql=MIGRATION_008_DOWN,
    ),
]


def _ensure_migrations_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            checksum TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )


def apply_migrations(conn: sqlite3.Connection) -> list[str]:
    """Apply all pending migrations idempotently and return applied version IDs."""
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    _ensure_migrations_table(conn)
    applied = {
        r[0] for r in conn.execute("SELECT version FROM schema_migrations").fetchall()
    }
    newly_applied: list[str] = []
    now = utc_now_iso()
    for mig in MIGRATIONS:
        if mig.version in applied:
            continue
        conn.executescript(mig.up_sql)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute(
            """
            INSERT INTO schema_migrations (version, name, checksum, applied_at)
            VALUES (?, ?, ?, ?)
            """,
            (mig.version, mig.name, mig.checksum, now),
        )
        newly_applied.append(mig.version)
    conn.commit()
    return newly_applied


def rollback_to(conn: sqlite3.Connection, target_version: str) -> list[str]:
    """Rollback migrations strictly newer than target_version (reversible migrations only)."""
    _ensure_migrations_table(conn)
    conn.execute("PRAGMA foreign_keys = ON;")
    applied_rows = conn.execute(
        "SELECT version FROM schema_migrations ORDER BY version DESC"
    ).fetchall()
    applied_versions = [r[0] for r in applied_rows]
    mig_map = {m.version: m for m in MIGRATIONS}
    rolled_back: list[str] = []

    for ver in applied_versions:
        if ver <= target_version:
            break
        mig = mig_map.get(ver)
        if mig and ver != "001":
            conn.executescript(mig.down_sql)
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("DELETE FROM schema_migrations WHERE version = ?", (ver,))
            rolled_back.append(ver)
    conn.commit()
    return rolled_back


def list_applied_migrations(conn: sqlite3.Connection) -> list[dict[str, str]]:
    _ensure_migrations_table(conn)
    rows = conn.execute(
        "SELECT version, name, checksum, applied_at FROM schema_migrations ORDER BY version ASC"
    ).fetchall()
    return [
        {
            "version": r[0],
            "name": r[1],
            "checksum": r[2],
            "applied_at": r[3],
        }
        for r in rows
    ]
