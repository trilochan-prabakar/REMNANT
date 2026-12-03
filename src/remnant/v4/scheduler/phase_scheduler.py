"""Named multi-phase schedule coordinator."""
from __future__ import annotations

from remnant.v4.core.events import EventJournal
from remnant.v4.scheduler.barriers import BarrierAlreadyReleased
from remnant.v4.scheduler.cohort import CohortBarrier, CohortSnapshot


class PhaseScheduler:
    """Own named cohort barriers for one controlled experiment schedule."""

    def __init__(self, journal: EventJournal | None = None) -> None:
        self.journal = journal if journal is not None else EventJournal()
        self._phases: dict[str, CohortBarrier] = {}

    def register_phase(
        self, name: str, participants: tuple[str, ...] | list[str]
    ) -> CohortBarrier:
        if not isinstance(name, str) or not name.strip() or len(name) > 128:
            raise ValueError("phase name must be 1-128 non-whitespace characters")
        if name in self._phases:
            raise ValueError(f"phase {name!r} is already registered")
        barrier = CohortBarrier(name, participants, journal=self.journal)
        self._phases[name] = barrier
        return barrier

    def get_phase(self, name: str) -> CohortBarrier:
        try:
            return self._phases[name]
        except KeyError as exc:
            raise KeyError(f"phase {name!r} is not registered") from exc

    async def wait_for_phase(self, name: str, *, timeout: float = 10.0) -> None:
        await self.get_phase(name).wait_for_all(timeout=timeout)

    def release_phase(self, name: str) -> None:
        self.get_phase(name).release()

    def abort_all(self, reason: str) -> None:
        for barrier in self._phases.values():
            try:
                barrier.abort(reason)
            except BarrierAlreadyReleased:
                continue

    def snapshots(self) -> tuple[CohortSnapshot, ...]:
        return tuple(self._phases[name].snapshot() for name in sorted(self._phases))
