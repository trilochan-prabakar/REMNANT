"""Multi-participant phase barriers for leader/follower experiments."""
from __future__ import annotations

import asyncio
import math
import re
from dataclasses import dataclass

from remnant.v4.core.events import EventJournal, EventType
from remnant.v4.scheduler.barriers import (
    BarrierAborted,
    BarrierAlreadyReleased,
    BarrierNotReached,
)


@dataclass(frozen=True, slots=True)
class CohortSnapshot:
    name: str
    expected_participants: tuple[str, ...]
    arrived_participants: tuple[str, ...]
    released: bool
    aborted: bool


class CohortBarrier:
    """Hold a known set of participants until the controller releases the phase."""

    def __init__(
        self,
        name: str,
        participants: tuple[str, ...] | list[str],
        *,
        journal: EventJournal | None = None,
    ) -> None:
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", name):
            raise ValueError("barrier name must be a safe 1-128 character label")
        if not isinstance(participants, (tuple, list)) or not 2 <= len(participants) <= 64:
            raise ValueError("participants must contain between 2 and 64 labels")
        if any(not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", item) for item in participants):
            raise ValueError("participant labels must be safe 1-128 character labels")
        if len(set(participants)) != len(participants):
            raise ValueError("participant labels must be unique")

        self.name = name
        self.expected = tuple(participants)
        self.journal = journal if journal is not None else EventJournal()
        self._arrived: set[str] = set()
        self._lock = asyncio.Lock()
        self._all_arrived = asyncio.Event()
        self._released = asyncio.Event()
        self._aborted = asyncio.Event()
        self._abort_reason: str | None = None

    async def arrive(
        self, participant: str, *, request_id: str | None = None, timeout: float = 10.0
    ) -> None:
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not math.isfinite(float(timeout))
            or timeout <= 0
        ):
            raise ValueError("timeout must be a positive number")
        if request_id is not None and (not isinstance(request_id, str) or not request_id.strip()):
            raise ValueError("request_id must be a non-empty string or None")
        if participant not in self.expected:
            raise ValueError(f"unknown participant {participant!r} for barrier {self.name!r}")

        async with self._lock:
            self._raise_if_aborted()
            if self._released.is_set():
                raise BarrierAlreadyReleased(f"barrier {self.name!r} has already been released")
            if participant in self._arrived:
                raise ValueError(f"participant {participant!r} arrived more than once")
            self._arrived.add(participant)
            self.journal.record(
                EventType.BARRIER_REACHED,
                request_id=request_id,
                principal_label=participant,
                metadata={
                    "barrier": self.name,
                    "participant": participant,
                    "arrived_count": len(self._arrived),
                    "expected_count": len(self.expected),
                },
            )
            if len(self._arrived) == len(self.expected):
                self._all_arrived.set()

        try:
            await asyncio.wait_for(self._released.wait(), timeout=float(timeout))
        except TimeoutError as exc:
            self.abort(f"participant {participant!r} timed out at barrier {self.name!r}")
            raise TimeoutError(f"timed out waiting for barrier {self.name!r} release") from exc

        self._raise_if_aborted()
        self.journal.record(
            EventType.BARRIER_RELEASED,
            request_id=request_id,
            principal_label=participant,
            metadata={"barrier": self.name, "participant": participant},
        )

    async def wait_for_all(self, *, timeout: float = 10.0) -> None:
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not math.isfinite(float(timeout))
            or timeout <= 0
        ):
            raise ValueError("timeout must be a positive number")
        try:
            await asyncio.wait_for(self._all_arrived.wait(), timeout=float(timeout))
        except TimeoutError as exc:
            self.abort(f"not all participants reached barrier {self.name!r}")
            raise TimeoutError(f"timed out waiting for participants at barrier {self.name!r}") from exc
        self._raise_if_aborted()

    def release(self) -> None:
        self._raise_if_aborted()
        if self._released.is_set():
            raise BarrierAlreadyReleased(f"barrier {self.name!r} has already been released")
        if len(self._arrived) != len(self.expected):
            raise BarrierNotReached(
                f"barrier {self.name!r} reached by {len(self._arrived)}/{len(self.expected)} participants"
            )
        self._released.set()
        self.journal.record(
            EventType.BARRIER_RELEASED,
            metadata={"barrier": self.name, "controller_release": True},
        )

    def abort(self, reason: str) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("abort reason must be non-empty")
        if self._released.is_set():
            raise BarrierAlreadyReleased(f"barrier {self.name!r} has already been released")
        if self._aborted.is_set():
            return
        self._abort_reason = reason
        self._aborted.set()
        self._all_arrived.set()
        self._released.set()
        self.journal.record(
            EventType.ERROR,
            metadata={"component": "cohort_barrier", "barrier": self.name, "reason_code": "cohort_aborted"},
        )

    def snapshot(self) -> CohortSnapshot:
        return CohortSnapshot(
            name=self.name,
            expected_participants=self.expected,
            arrived_participants=tuple(item for item in self.expected if item in self._arrived),
            released=self._released.is_set() and not self._aborted.is_set(),
            aborted=self._aborted.is_set(),
        )

    def _raise_if_aborted(self) -> None:
        if self._aborted.is_set():
            raise BarrierAborted(self._abort_reason or f"barrier {self.name!r} was aborted")
