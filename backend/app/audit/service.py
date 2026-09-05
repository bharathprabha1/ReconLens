from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class AuditEvent:
    event_id: str
    exception_id: str
    action: str
    actor: str
    status: str
    reason: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class AuditService:
    """In-memory audit trail for human-approved exception decisions."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []
        self._counter = 0

    def record(
        self,
        exception_id: str,
        action: str,
        actor: str = "finance_operator",
        status: str = "completed",
        reason: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        self._counter += 1

        event = AuditEvent(
            event_id=f"AUD-{self._counter:05d}",
            exception_id=exception_id,
            action=action,
            actor=actor,
            status=status,
            reason=reason,
            metadata=metadata or {},
        )

        self._events.append(event)
        return event

    def list_events(
        self,
        exception_id: str | None = None,
    ) -> list[AuditEvent]:
        if exception_id is None:
            return list(self._events)

        return [
            event
            for event in self._events
            if event.exception_id == exception_id
        ]

    def clear(self) -> None:
        self._events.clear()
        self._counter = 0
