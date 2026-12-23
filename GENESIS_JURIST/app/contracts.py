"""Typed domain contracts for GigaLegal Demo 2026 (Stage 01).

All modules — whether mock, partial, or implemented — share the same typed
event envelope and handler contract so algorithms can be swapped without
changing module wiring.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class DomainContour(str, Enum):
    WORKPLACE = "workplace"          # 1. Рабочая среда
    READONLY_INPUT = "readonly_in"   # 2. Read-Only вход
    COLLECTOR = "collector"          # 3. Собиратель
    SNAPSHOT = "snapshot"            # 4. Слепок (профиль / релиз)
    OUTPUT = "output"                # 5. Выход (API / MCP / SKILL)
    EXTERNAL = "external"            # 6. Внешняя платформа
    INTERACTIVE_GATEWAY = "interactive_gateway"  # Двусторонний интерактивный шлюз
    GUIDE_OVERLAY = "guide_overlay"  # Гид поверх всех контуров


class LogicalArea(str, Enum):
    CORE = "core"
    WORKPLACE = "workplace"
    TOOLS = "tools"
    LEGAL = "legal"
    INFORMATION = "information"
    AUTHORING = "authoring"
    INSTRUCTIONS = "instructions"
    COMMUNICATION = "communication"
    INGESTION = "ingestion"
    COLLECTOR = "collector"
    PROFILE = "profile"
    GRAPHS = "graphs"
    RELEASES = "releases"
    GATEWAY = "gateway"
    EXTERNAL = "external"
    DEMO = "demo"
    AUDIT = "audit"
    TESTS = "tests"


class ImplementationStatus(str, Enum):
    IMPLEMENTED = "implemented"
    PARTIAL = "partial"
    MOCK = "mock"
    PLANNED = "planned"
    DISABLED = "disabled"


class ModuleEntry(BaseModel):
    """Canonical descriptor for a module in MODULE_REGISTRY."""

    id: str
    title: str
    contour: DomainContour
    area: LogicalArea
    route: str
    api_group: str
    input_contract: str
    output_contract: str
    events_emitted: list[str] = Field(default_factory=list)
    events_consumed: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    permissions: str = "demo_local"
    status: ImplementationStatus
    scenarios: list[str] = Field(default_factory=list)
    tests: list[str] = Field(default_factory=list)
    reuse_source: str | None = None
    notes: str = ""


class MockRegistryEntry(BaseModel):
    """Explicit disclosure of simulated mechanisms (MOCK_REGISTRY)."""

    mock_id: str
    module_id: str
    component: str
    status: ImplementationStatus
    what_is_real: str
    what_is_simulated: str
    contract_name: str
    replacement_target: str


class EventEnvelope(BaseModel):
    """Canonical event contract persisted in the durable SQLite journal."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: str
    schema_version: str = "1.0"
    occurred_at: str = Field(default_factory=utc_now_iso)
    recorded_at: str = Field(default_factory=utc_now_iso)
    producer: str
    actor_id: str = "system"
    object_type: str
    object_id: str
    correlation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    causation_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    demo_flag: bool = True
    idempotency_key: str | None = None


class HandlerResult(BaseModel):
    """Uniform handler output contract for both mock and real algorithms."""

    ok: bool = True
    handler_id: str
    mode: str = Field(default="mock", pattern="^(real|mock|partial)$")
    output: dict[str, Any] = Field(default_factory=dict)
    emitted_events: list[EventEnvelope] = Field(default_factory=list)
    error: str | None = None


class DispatchReceipt(BaseModel):
    """Result of publishing an EventEnvelope through the EventBus."""

    event_id: str
    type: str
    idempotency_key: str | None = None
    duplicate: bool = False
    stored: bool = True
    handler_results: list[HandlerResult] = Field(default_factory=list)
    failed_handlers: list[str] = Field(default_factory=list)


class DomainHandler(ABC):
    """Shared handler interface for mock and real domain implementations."""

    handler_id: str
    mode: str = "mock"  # "real" | "mock" | "partial"
    subscribed_types: tuple[str, ...] = ()

    @abstractmethod
    def handle(self, event: EventEnvelope) -> HandlerResult:
        """Process an event deterministically and return a typed HandlerResult."""


# --- Core Domain DTOs (contracts shared between UI, REST, MCP, EventBus) ---

class PositionDTO(BaseModel):
    position_id: str
    profile_id: str
    title: str
    rule_text: str
    legal_basis: str
    all_terms: list[str] = Field(default_factory=list)
    exclude_terms: list[str] = Field(default_factory=list)
    status: str
    temporal: str = "current"
    version: int = 1
    source_channel: str = "baseline"
    source_case_id: str | None = None
    valid_time: str | None = None
    recorded_time: str | None = None
    claim: str | None = None
    ground: str | None = None
    warrant: str | None = None
    rebuttal: str | None = None


class ShiftObjectDTO(BaseModel):
    shift_id: str
    profile_id: str
    case_id: str | None = None
    title: str
    shift_kind: str
    valid_time: str
    recorded_time: str
    claim: str
    ground: str
    warrant: str
    rebuttal: str
    diagnostic_questions: list[str] = Field(default_factory=list)
    interrupt_decision: str
    affected_nodes_count: int = 0
    linked_position_ids: list[str] = Field(default_factory=list)
    status: str


class ExternalQueryDTO(BaseModel):
    profile_id: str = "expert-civil-zhkh"
    version: str | None = None
    query: str
    client_name: str = "GigaLegal-API-Client"


class MigrationInfo(BaseModel):
    version: str
    name: str
    checksum: str
    applied_at: str
