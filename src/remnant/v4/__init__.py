"""REMNANT V4: PRISM-Cache phase-aware principal-isolation framework.

The V4 API is additive. V1/V2/V3 packages and public contracts remain unchanged.
"""

from remnant.v4.core.events import EventJournal, EventType, ExperimentEvent
from remnant.v4.origin.lab import OriginLab, OriginObservation
from remnant.v4.scheduler.barriers import (
    AsyncBarrier,
    BarrierAborted,
    BarrierAlreadyReleased,
    BarrierNotReached,
)

__all__ = [
    "AsyncBarrier",
    "BarrierAborted",
    "BarrierAlreadyReleased",
    "BarrierNotReached",
    "EventJournal",
    "EventType",
    "ExperimentEvent",
    "OriginLab",
    "OriginObservation",
]
