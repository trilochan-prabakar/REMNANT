"""Explicit one-shot barriers for deterministic experiment coordination.

A barrier proves only that a participant reached this framework-controlled
checkpoint. It does not prove that an external proxy reached an internal phase.
"""
from __future__ import annotations

import asyncio
import math
import re
from dataclasses import dataclass


class BarrierError(RuntimeError):
    """Base error for barrier lifecycle failures."""


class BarrierAborted(BarrierError):
    """Raised when a barrier is aborted before release."""


class BarrierAlreadyReleased(BarrierError):
    """Raised when a one-shot barrier is released more than once."""


class BarrierNotReached(BarrierError):
    """Raised when a controller attempts to release before participant arrival."""


@dataclass(frozen=True, slots=True)
class BarrierSnapshot:
    name: str
    reached: bool
    released: bool
    aborted: bool


class AsyncBarrier:
    """A reusable-waiter, one-shot gate controlled by the experiment runner."""

    def __init__(self, name: str) -> None:
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", name):
            raise ValueError("barrier name must be a safe 1-128 character label")
        self.name = name
        self._reached = asyncio.Event()
        self._released = asyncio.Event()
        self._aborted = asyncio.Event()
        self._reason: str | None = None

    async def checkpoint(self, *, timeout: float = 10.0) -> None:
        """Mark arrival and wait until the controller releases this checkpoint."""
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not math.isfinite(float(timeout))
            or timeout <= 0
        ):
            raise ValueError("timeout must be a positive number")
        if self._aborted.is_set():
            raise BarrierAborted(self._reason or f"barrier {self.name!r} was aborted")
        self._reached.set()
        try:
            await asyncio.wait_for(self._released.wait(), timeout=float(timeout))
        except TimeoutError as exc:
            raise TimeoutError(f"timed out waiting at barrier {self.name!r}") from exc
        if self._aborted.is_set():
            raise BarrierAborted(self._reason or f"barrier {self.name!r} was aborted")

    async def wait_until_reached(self, *, timeout: float = 10.0) -> None:
        """Wait until a participant has arrived, without releasing it."""
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not math.isfinite(float(timeout))
            or timeout <= 0
        ):
            raise ValueError("timeout must be a positive number")
        await asyncio.wait_for(self._reached.wait(), timeout=float(timeout))
        if self._aborted.is_set():
            raise BarrierAborted(self._reason or f"barrier {self.name!r} was aborted")

    def release(self) -> None:
        if self._aborted.is_set():
            raise BarrierAborted(self._reason or f"barrier {self.name!r} was aborted")
        if self._released.is_set():
            raise BarrierAlreadyReleased(f"barrier {self.name!r} has already been released")
        if not self._reached.is_set():
            raise BarrierNotReached(f"barrier {self.name!r} has not been reached")
        self._released.set()

    def abort(self, reason: str) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("abort reason must be non-empty")
        if self._aborted.is_set():
            return
        if self._released.is_set():
            raise BarrierAlreadyReleased(f"barrier {self.name!r} has already been released")
        self._reason = reason
        self._aborted.set()
        self._reached.set()
        self._released.set()

    def snapshot(self) -> BarrierSnapshot:
        return BarrierSnapshot(
            name=self.name,
            reached=self._reached.is_set(),
            released=self._released.is_set() and not self._aborted.is_set(),
            aborted=self._aborted.is_set(),
        )
