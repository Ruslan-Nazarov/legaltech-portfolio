"""Durable local event dispatcher with idempotency, retries, and error journal.

Uses SQLite WAL tables `domain_event` and `event_dispatch_log` — no Kafka or
external broker required for the demo stand.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from .contracts import DispatchReceipt, DomainHandler, EventEnvelope, HandlerResult, utc_now_iso


class EventBus:
    """Persistent, idempotent local event bus over SQLite."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[DomainHandler]] = {}

    def register(self, handler: DomainHandler) -> None:
        for ev_type in handler.subscribed_types:
            bucket = self._handlers.setdefault(ev_type, [])
            if all(h.handler_id != handler.handler_id for h in bucket):
                bucket.append(handler)

    def _get_existing_event(
        self, conn: sqlite3.Connection, event: EventEnvelope
    ) -> sqlite3.Row | None:
        if event.idempotency_key:
            row = conn.execute(
                "SELECT * FROM domain_event WHERE idempotency_key = ?",
                (event.idempotency_key,),
            ).fetchone()
            if row:
                return row
        return conn.execute(
            "SELECT * FROM domain_event WHERE event_id = ?",
            (event.event_id,),
        ).fetchone()

    def publish(self, conn: sqlite3.Connection, event: EventEnvelope) -> DispatchReceipt:
        """Persist event once (idempotent) and dispatch to matching handlers."""
        existing = self._get_existing_event(conn, event)
        if existing:
            return DispatchReceipt(
                event_id=existing["event_id"],
                type=existing["type"],
                idempotency_key=existing["idempotency_key"],
                duplicate=True,
                stored=False,
                handler_results=[],
                failed_handlers=[],
            )

        recorded_at = event.recorded_at or utc_now_iso()
        conn.execute(
            """
            INSERT INTO domain_event (
                event_id, type, schema_version, occurred_at, recorded_at,
                producer, actor_id, object_type, object_id,
                correlation_id, causation_id, payload_json, demo_flag, idempotency_key
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.event_id,
                event.type,
                event.schema_version,
                event.occurred_at,
                recorded_at,
                event.producer,
                event.actor_id,
                event.object_type,
                event.object_id,
                event.correlation_id,
                event.causation_id,
                json.dumps(event.payload, ensure_ascii=False),
                1 if event.demo_flag else 0,
                event.idempotency_key,
            ),
        )

        handlers = self._handlers.get(event.type, []) + self._handlers.get("*", [])
        results: list[HandlerResult] = []
        failed: list[str] = []

        for handler in handlers:
            res = self._invoke_and_log(conn, event, handler)
            results.append(res)
            if not res.ok:
                failed.append(handler.handler_id)

        return DispatchReceipt(
            event_id=event.event_id,
            type=event.type,
            idempotency_key=event.idempotency_key,
            duplicate=False,
            stored=True,
            handler_results=results,
            failed_handlers=failed,
        )

    def _invoke_and_log(
        self,
        conn: sqlite3.Connection,
        event: EventEnvelope,
        handler: DomainHandler,
    ) -> HandlerResult:
        now = utc_now_iso()
        try:
            res = handler.handle(event)
            status = "succeeded" if res.ok else "failed"
            error_text = res.error
        except Exception as exc:  # pragma: no cover - defensive path
            res = HandlerResult(
                ok=False,
                handler_id=handler.handler_id,
                mode=handler.mode,
                error=str(exc),
            )
            status = "failed"
            error_text = str(exc)

        prev = conn.execute(
            """
            SELECT dispatch_id, attempts FROM event_dispatch_log
            WHERE event_id = ? AND handler_id = ?
            """,
            (event.event_id, handler.handler_id),
        ).fetchone()
        if prev:
            conn.execute(
                """
                UPDATE event_dispatch_log
                SET status = ?, attempts = ?, last_error = ?, output_json = ?, updated_at = ?
                WHERE dispatch_id = ?
                """,
                (
                    status,
                    prev["attempts"] + 1,
                    error_text,
                    json.dumps(res.output, ensure_ascii=False),
                    now,
                    prev["dispatch_id"],
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO event_dispatch_log (
                    event_id, handler_id, handler_mode, status, attempts,
                    last_error, output_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    handler.handler_id,
                    handler.mode,
                    status,
                    error_text,
                    json.dumps(res.output, ensure_ascii=False),
                    now,
                    now,
                ),
            )
        return res

    def retry_failed(self, conn: sqlite3.Connection, event_id: str) -> list[HandlerResult]:
        """Retry only handlers that previously failed for the given event_id."""
        ev_row = conn.execute(
            "SELECT * FROM domain_event WHERE event_id = ?", (event_id,)
        ).fetchone()
        if not ev_row:
            return []
        event = deserialize_domain_event(ev_row)

        failed_rows = conn.execute(
            """
            SELECT handler_id FROM event_dispatch_log
            WHERE event_id = ? AND status = 'failed'
            """,
            (event_id,),
        ).fetchall()
        failed_ids = {r["handler_id"] for r in failed_rows}
        handlers = [
            h
            for h in (self._handlers.get(event.type, []) + self._handlers.get("*", []))
            if h.handler_id in failed_ids
        ]
        return [self._invoke_and_log(conn, event, h) for h in handlers]


def deserialize_domain_event(row: Any) -> EventEnvelope:
    return EventEnvelope(
        event_id=row["event_id"],
        type=row["type"],
        schema_version=row["schema_version"],
        occurred_at=row["occurred_at"],
        recorded_at=row["recorded_at"],
        producer=row["producer"],
        actor_id=row["actor_id"],
        object_type=row["object_type"],
        object_id=row["object_id"],
        correlation_id=row["correlation_id"],
        causation_id=row["causation_id"],
        payload=json.loads(row["payload_json"]),
        demo_flag=bool(row["demo_flag"]),
        idempotency_key=row["idempotency_key"],
    )


def list_domain_events(
    conn: sqlite3.Connection,
    limit: int = 50,
    correlation_id: str | None = None,
) -> list[dict[str, Any]]:
    if correlation_id:
        rows = conn.execute(
            """
            SELECT * FROM domain_event
            WHERE correlation_id = ?
            ORDER BY seq ASC
            LIMIT ?
            """,
            (correlation_id, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM domain_event ORDER BY seq DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [deserialize_domain_event(r).model_dump() for r in rows]


class RecordingMockHandler(DomainHandler):
    """Default mock handler demonstrating uniform contract without altering legacy data."""

    def __init__(self, handler_id: str, subscribed_types: tuple[str, ...], mode: str = "mock") -> None:
        self.handler_id = handler_id
        self.subscribed_types = subscribed_types
        self.mode = mode

    def handle(self, event: EventEnvelope) -> HandlerResult:
        return HandlerResult(
            ok=True,
            handler_id=self.handler_id,
            mode=self.mode,
            output={
                "accepted_event_id": event.event_id,
                "event_type": event.type,
                "object_ref": f"{event.object_type}:{event.object_id}",
                "simulated": self.mode == "mock",
            },
        )


def build_default_event_bus() -> EventBus:
    bus = EventBus()
    bus.register(RecordingMockHandler("collector.observer.mock", ("CONFLICT_DETECTED", "CASE_EDITED"), mode="mock"))
    bus.register(RecordingMockHandler("collector.history.real", ("BITEMPORAL_CHECKED",), mode="real"))
    bus.register(RecordingMockHandler("collector.diagnostics.partial", ("SELF_CHECK_DONE",), mode="partial"))
    bus.register(RecordingMockHandler("collector.interview.partial", ("INTERVIEW_CAPTURED",), mode="partial"))
    bus.register(RecordingMockHandler("profile.packager.real", ("SHIFT_PACKAGED",), mode="real"))
    bus.register(RecordingMockHandler("gateway.publisher.real", ("RELEASE_PUBLISHED",), mode="real"))
    bus.register(RecordingMockHandler("output.compiler.real", ("package.compiled",), mode="real"))
    bus.register(RecordingMockHandler("output.publisher.real", ("package.published",), mode="real"))
    bus.register(RecordingMockHandler("external.logger.real", ("external.request_completed",), mode="real"))
    bus.register(RecordingMockHandler("demo.engine.real", ("demo.step_executed", "demo.scenario_completed", "demo.target_missing", "demo.synthetic_reset"), mode="real"))
    return bus
