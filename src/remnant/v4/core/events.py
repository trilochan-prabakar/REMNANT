"""Immutable, ordered, secret-conscious event records for V4 experiments."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from threading import Lock
from typing import Any
from uuid import uuid4


class EventType(StrEnum):
    EXPERIMENT_STARTED = "experiment.started"
    EXPERIMENT_FINISHED = "experiment.finished"
    REQUEST_RECEIVED = "request.received"
    AUTHORIZATION_DECIDED = "authorization.decided"
    AUTHENTICATION_EVALUATED = "authentication.evaluated"
    AUTH_ADMISSION_DECIDED = "authentication.admission_decided"
    COALESCING_LEADER_STARTED = "coalescing.leader_started"
    COALESCING_FOLLOWER_JOINED = "coalescing.follower_joined"
    COALESCING_FLIGHT_COMPLETED = "coalescing.flight_completed"
    ORIGIN_RESPONSE_READY = "origin.response_ready"
    ORIGIN_BODY_CHUNK_EMITTED = "origin.body_chunk_emitted"
    BARRIER_REACHED = "scheduler.barrier_reached"
    BARRIER_RELEASED = "scheduler.barrier_released"
    AUTH_STATE_CHANGED = "authentication.state_changed"
    ERROR = "experiment.error"


_SENSITIVE_KEY = re.compile(
    r"(authorization|cookie|token|secret|password|credential|api[-_]?key|canary|body)",
    re.IGNORECASE,
)
_SAFE_METADATA_KEYS = {
    "resource_id", "allowed", "status_code", "checkpoint", "barrier",
    "chunk_index", "chunk_bytes", "change", "identity_validity",
    "result_state", "previous_state", "current_state", "component",
    "decision", "participant", "arrived_count", "expected_count",
    "controller_release", "reason_code", "key_mode", "leader_principal",
    "follower_count", "origin_status", "revalidated", "flight_id",
}
_SAFE_LABEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_ALLOWED_VALUE_TYPES = (str, int, float, bool, type(None))


def _safe_metadata(metadata: dict[str, Any] | None) -> tuple[tuple[str, str | int | float | bool | None], ...]:
    if metadata is None:
        return ()
    if not isinstance(metadata, dict):
        raise TypeError("metadata must be a dictionary")
    safe: list[tuple[str, str | int | float | bool | None]] = []
    for key, value in metadata.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("metadata keys must be non-empty strings")
        if _SENSITIVE_KEY.search(key):
            raise ValueError(f"sensitive metadata key is not permitted: {key}")
        if key not in _SAFE_METADATA_KEYS:
            raise ValueError(f"metadata key is not in the approved evidence schema: {key}")
        if not isinstance(value, _ALLOWED_VALUE_TYPES):
            raise TypeError(f"metadata value for {key!r} must be a scalar")
        if isinstance(value, str) and not _SAFE_LABEL.fullmatch(value):
            raise ValueError(f"metadata value for {key!r} must be a safe synthetic label")
        safe.append((key, value))
    return tuple(sorted(safe))


@dataclass(frozen=True, slots=True)
class ExperimentEvent:
    """One immutable event. Sequence numbers are assigned by EventJournal."""

    event_id: str
    experiment_id: str
    sequence: int
    event_type: EventType
    occurred_at: str
    request_id: str | None
    principal_label: str | None
    metadata: tuple[tuple[str, str | int | float | bool | None], ...]


class EventJournal:
    """Thread-safe append-only in-memory event journal for one experiment."""

    def __init__(self, experiment_id: str | None = None) -> None:
        self.experiment_id = experiment_id or uuid4().hex
        if not isinstance(self.experiment_id, str) or not _SAFE_LABEL.fullmatch(self.experiment_id):
            raise ValueError("experiment_id must be a safe synthetic label")
        self._events: list[ExperimentEvent] = []
        self._lock = Lock()

    def record(
        self,
        event_type: EventType,
        *,
        request_id: str | None = None,
        principal_label: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ExperimentEvent:
        if not isinstance(event_type, EventType):
            raise TypeError("event_type must be an EventType")
        for name, value in (("request_id", request_id), ("principal_label", principal_label)):
            if value is not None and (not isinstance(value, str) or not _SAFE_LABEL.fullmatch(value)):
                raise ValueError(f"{name} must be a safe synthetic label or None")
        safe = _safe_metadata(metadata)
        with self._lock:
            event = ExperimentEvent(
                event_id=uuid4().hex,
                experiment_id=self.experiment_id,
                sequence=len(self._events) + 1,
                event_type=event_type,
                occurred_at=datetime.now(timezone.utc).isoformat(),
                request_id=request_id,
                principal_label=principal_label,
                metadata=safe,
            )
            self._events.append(event)
            return event

    def snapshot(self) -> tuple[ExperimentEvent, ...]:
        with self._lock:
            return tuple(self._events)

    def __len__(self) -> int:
        with self._lock:
            return len(self._events)
