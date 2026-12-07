"""Differential identity-dimension discovery primitives."""
from remnant.v4.identity.discovery import (
    DiscoveryResult, IdentityDimension, IdentityDimensionLocation,
    IdentityDiscoveryEngine, ProbeRequest, ProbeResponse, ResponseFingerprint,
)
from remnant.v4.identity.interaction import (
    FactorialCell, PairwiseInteractionDiscovery, PairwiseInteractionResult,
)
from remnant.v4.identity.experiment import (
    PairwiseCellObservation, PairwiseExperimentResult,
    PairwiseInteractionExperimentRunner, build_pairwise_experiment_report,
    render_pairwise_experiment_report,
)
from remnant.v4.identity.report import (
    build_identity_discovery_report, render_identity_discovery_report,
    build_pairwise_interaction_report, render_pairwise_interaction_report,
)

__all__ = [
    "DiscoveryResult", "IdentityDimension", "IdentityDimensionLocation",
    "IdentityDiscoveryEngine", "ProbeRequest", "ProbeResponse", "ResponseFingerprint",
    "build_identity_discovery_report", "render_identity_discovery_report",
    "build_pairwise_interaction_report", "render_pairwise_interaction_report",
    "FactorialCell", "PairwiseInteractionDiscovery", "PairwiseInteractionResult",
    "PairwiseCellObservation", "PairwiseExperimentResult",
    "PairwiseInteractionExperimentRunner", "build_pairwise_experiment_report",
    "render_pairwise_experiment_report",
]
