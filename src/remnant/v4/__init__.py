"""REMNANT V4: PRISM-Cache phase-aware principal-isolation framework.

The V4 API is additive. V1/V2/V3 packages and public contracts remain unchanged.
"""

from remnant.v4.adapters.synthetic import CoalescingKeyMode, SyntheticCoalescer
from remnant.v4.authentication.state import (
    AuthDecision,
    AuthDecisionStatus,
    AuthStateController,
    AuthenticationResultState,
    CredentialState,
)
from remnant.v4.core.config import ConfigFormatError, PrincipalConfig, V4ConfigLoader, V4ExperimentConfig
from remnant.v4.core.events import EventJournal, EventType, ExperimentEvent
from remnant.v4.core.runner import SyntheticExperimentResult, SyntheticExperimentRunner
from remnant.v4.evidence.sqlite import V4EvidenceStore
from remnant.v4.identity.discovery import (
    DiscoveryResult, IdentityDimension, IdentityDimensionLocation,
    IdentityDiscoveryEngine, ProbeRequest, ProbeResponse, ResponseFingerprint,
)
from remnant.v4.adapters.httpx_client import AdapterOperationUnsupported, HTTPXBlackBoxAdapter
from remnant.v4.adapters.base import (
    AdapterCapabilities, AdapterPhase, ProxyAdapter, ProxyObservation,
    ProxyRequest, ProxyResponse,
)
from remnant.v4.origin.lab import OriginLab, OriginObservation
from remnant.v4.reporting.metrics import EvaluationCase, EvaluationMetrics, evaluate_cases, wilson_interval
from remnant.v4.oracle.recipient import (
    OracleClassification,
    RecipientDecision,
    evaluate_recipient,
)
from remnant.v4.scheduler.cohort import CohortBarrier, CohortSnapshot
from remnant.v4.scheduler.phase_scheduler import PhaseScheduler
from remnant.v4.scheduler.barriers import (
    AsyncBarrier,
    BarrierAborted,
    BarrierAlreadyReleased,
    BarrierNotReached,
)

__all__ = [
    "AsyncBarrier",
    "AdapterOperationUnsupported",
    "HTTPXBlackBoxAdapter",
    "AdapterCapabilities",
    "AdapterPhase",
    "ProxyAdapter",
    "ProxyObservation",
    "ProxyRequest",
    "ProxyResponse",
    "DiscoveryResult",
    "IdentityDimension",
    "IdentityDimensionLocation",
    "IdentityDiscoveryEngine",
    "ProbeRequest",
    "ProbeResponse",
    "ResponseFingerprint",
    "CoalescingKeyMode",
    "SyntheticCoalescer",
    "AuthDecision",
    "AuthDecisionStatus",
    "AuthStateController",
    "AuthenticationResultState",
    "CredentialState",
    "CohortBarrier",
    "CohortSnapshot",
    "PhaseScheduler",
    "BarrierAborted",
    "BarrierAlreadyReleased",
    "BarrierNotReached",
    "ConfigFormatError",
    "PrincipalConfig",
    "V4ConfigLoader",
    "V4ExperimentConfig",
    "SyntheticExperimentResult",
    "SyntheticExperimentRunner",
    "EventJournal",
    "V4EvidenceStore",
    "EventType",
    "ExperimentEvent",
    "EvaluationCase",
    "EvaluationMetrics",
    "evaluate_cases",
    "wilson_interval",
    "OracleClassification",
    "RecipientDecision",
    "evaluate_recipient",
    "OriginLab",
    "OriginObservation",
]
