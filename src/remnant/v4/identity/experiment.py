"""Authentication- and schedule-aware orchestration for pairwise identity probes.

Each factorial cell is an isolated synthetic run. Authentication transitions are
applied at a documented point relative to probe admission; denied or pending
cells are represented explicitly and never passed off as ordinary responses.
The output is descriptive evidence, not a cache-key or vulnerability verdict.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import re
from dataclasses import dataclass
from typing import Any

from remnant.v4.authentication.state import (
    AuthDecisionStatus,
    AuthStateController,
    AuthenticationResultState,
    CredentialState,
)
from remnant.v4.core.events import EventJournal
from remnant.v4.identity.discovery import (
    IdentityDimension,
    IdentityDiscoveryEngine,
    ProbeRequest,
    ProbeResponse,
    ProbeSender,
    ResponseFingerprint,
)
from remnant.v4.identity.interaction import (
    FactorialCell,
    PairwiseInteractionResult,
)
from remnant.v4.identity.report import build_pairwise_interaction_report
from remnant.v4.scheduler.phase_scheduler import PhaseScheduler


_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_PHASED = "phased"
_CONCURRENT = "concurrent"


@dataclass(frozen=True, slots=True)
class PairwiseCellObservation:
    """Secret-free evidence and execution context for one 2x2 factorial cell."""

    pair_id: str
    first_dimension: str
    second_dimension: str
    first_level: str
    second_level: str
    schedule_mode: str
    transition_timing: str
    credential_state: str
    authentication_result_state: str
    authentication_decision: str
    response_status: int
    fingerprint: ResponseFingerprint
    event_count: int
    phase_released: bool


@dataclass(frozen=True, slots=True)
class PairwiseExperimentResult:
    """Combined pairwise results and per-cell orchestration evidence."""

    schedule_mode: str
    interactions: tuple[PairwiseInteractionResult, ...]
    observations: tuple[PairwiseCellObservation, ...]
    valid: bool
    invalid_reasons: tuple[str, ...]


class PairwiseInteractionExperimentRunner:
    """Run 2x2 identity probes with isolated auth state and explicit scheduling.

    The supplied sender represents an authorized, controlled probe target. The
    runner enforces synthetic authentication before invoking it. It does not
    model a real reverse proxy, infer cache-key membership, or establish a
    vulnerability.
    """

    def __init__(
        self,
        *,
        selected_headers: tuple[str, ...] | None = None,
        timeout_seconds: float = 5.0,
    ) -> None:
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not math.isfinite(float(timeout_seconds))
            or timeout_seconds <= 0
        ):
            raise ValueError("timeout_seconds must be a positive number")
        self.engine = IdentityDiscoveryEngine(selected_headers=selected_headers)
        self.timeout_seconds = float(timeout_seconds)

    async def run(
        self,
        baseline_request: ProbeRequest,
        dimensions: tuple[IdentityDimension, ...] | list[IdentityDimension],
        sender: ProbeSender,
        *,
        probe_set_id: str,
        schedule_mode: str = _PHASED,
        credential_initial: CredentialState = CredentialState.VALID,
        result_initial: AuthenticationResultState = AuthenticationResultState.FRESH,
        credential_transition: CredentialState | None = None,
        result_transition: AuthenticationResultState | None = None,
        pairs: tuple[tuple[str, str], ...] | list[tuple[str, str]] | None = None,
    ) -> PairwiseExperimentResult:
        if not isinstance(probe_set_id, str) or not _SAFE_ID.fullmatch(probe_set_id):
            raise ValueError("probe_set_id must be a safe 1-128 character identifier")
        if schedule_mode not in {_PHASED, _CONCURRENT}:
            raise ValueError("schedule_mode must be phased or concurrent")
        if not isinstance(baseline_request, ProbeRequest):
            raise TypeError("baseline_request must be a ProbeRequest")
        if not callable(sender):
            raise TypeError("sender must be an async callable")
        if not isinstance(dimensions, (tuple, list)) or len(dimensions) < 2:
            raise ValueError("at least two identity dimensions are required")
        if any(not isinstance(item, IdentityDimension) for item in dimensions):
            raise TypeError("dimensions must contain IdentityDimension values")
        if len({item.name for item in dimensions}) != len(dimensions):
            raise ValueError("dimension names must be unique")
        if not isinstance(credential_initial, CredentialState):
            raise TypeError("credential_initial must be a CredentialState")
        if not isinstance(result_initial, AuthenticationResultState):
            raise TypeError("result_initial must be an AuthenticationResultState")
        if credential_transition is not None and not isinstance(credential_transition, CredentialState):
            raise TypeError("credential_transition must be a CredentialState or None")
        if result_transition is not None and not isinstance(result_transition, AuthenticationResultState):
            raise TypeError("result_transition must be an AuthenticationResultState or None")

        by_name = {item.name: item for item in dimensions}
        if pairs is None:
            from itertools import combinations
            selected_pairs = tuple(combinations(by_name, 2))
        else:
            if not isinstance(pairs, (tuple, list)) or not pairs:
                raise ValueError("pairs must be a non-empty sequence")
            selected_pairs = tuple(tuple(pair) for pair in pairs)
            if any(len(pair) != 2 for pair in selected_pairs):
                raise ValueError("each pair must contain exactly two dimension names")
            if any(a == b or a not in by_name or b not in by_name for a, b in selected_pairs):
                raise ValueError("each pair must reference two distinct known dimensions")
            normalized = [tuple(sorted(pair)) for pair in selected_pairs]
            if len(normalized) != len(set(normalized)):
                raise ValueError("duplicate dimension pairs are not allowed")

        probe_set_digest = hashlib.sha256(probe_set_id.encode("utf-8")).hexdigest()[:12]
        interactions = []
        observations = []
        invalid_reasons = []
        for pair_index, (first_name, second_name) in enumerate(selected_pairs, start=1):
            first = by_name[first_name]
            second = by_name[second_name]
            fingerprints = {}
            for cell_index, (first_level, first_value, second_level, second_value) in enumerate(
                (
                    ("baseline", first.baseline_value, "baseline", second.baseline_value),
                    ("baseline", first.baseline_value, "variant", second.variant_value),
                    ("variant", first.variant_value, "baseline", second.baseline_value),
                    ("variant", first.variant_value, "variant", second.variant_value),
                ),
                start=1,
            ):
                request = self.engine._apply(baseline_request, first, first_value)
                request = self.engine._apply(request, second, second_value)
                pair_id = f"pair-{pair_index:03d}"
                cell_id = f"{pair_id}-cell-{cell_index:02d}"
                journal_id = f"ps-{probe_set_digest}-{cell_id}"
                journal = EventJournal(journal_id)
                auth = AuthStateController(journal)
                principal = "synthetic-probe"
                auth.register(
                    principal,
                    credential_state=credential_initial,
                    result_state=result_initial,
                )
                phase_released = False

                if schedule_mode == _CONCURRENT:
                    if credential_transition is not None:
                        auth.set_credential_state(principal, credential_transition)
                    if result_transition is not None:
                        auth.set_result_state(principal, result_transition)
                    transition_timing = "before_probe_dispatch"
                else:
                    scheduler = PhaseScheduler(journal)
                    phase_name = f"{cell_id}-admission"
                    scheduler.register_phase(phase_name, ["controller", "probe"])
                    barrier_probe = scheduler.get_phase(phase_name)
                    probe_arrival = asyncio.create_task(
                        barrier_probe.arrive("probe", timeout=self.timeout_seconds)
                    )
                    controller_arrival = __import__("asyncio").create_task(
                        barrier_probe.arrive("controller", timeout=self.timeout_seconds)
                    )
                    try:
                        await scheduler.wait_for_phase(phase_name, timeout=self.timeout_seconds)
                        if credential_transition is not None:
                            auth.set_credential_state(principal, credential_transition)
                        if result_transition is not None:
                            auth.set_result_state(principal, result_transition)
                        scheduler.release_phase(phase_name)
                        await asyncio.gather(probe_arrival, controller_arrival)
                        phase_released = scheduler.snapshots()[0].released
                    except BaseException:
                        scheduler.abort_all("pairwise cell aborted before admission")
                        for task in (probe_arrival, controller_arrival):
                            if not task.done():
                                task.cancel()
                        await __import__("asyncio").gather(
                            probe_arrival, controller_arrival, return_exceptions=True
                        )
                        raise
                    transition_timing = "after_phase_arrival_before_probe_dispatch"

                decision = auth.evaluate(principal)
                if decision.status is AuthDecisionStatus.DENY:
                    response = ProbeResponse(
                        403,
                        {"content-type": "application/json"},
                        b'{"error":"synthetic_authentication_denied"}',
                    )
                elif decision.status is AuthDecisionStatus.PENDING:
                    response = ProbeResponse(
                        503,
                        {"content-type": "application/json"},
                        b'{"error":"synthetic_authentication_pending"}',
                    )
                else:
                    response = await sender(request)
                    if not isinstance(response, ProbeResponse):
                        raise TypeError("sender must return ProbeResponse")

                fingerprint = self.engine._fingerprint(response)
                fingerprints[(first_level, second_level)] = fingerprint
                credential_state, result_state = auth.snapshot(principal)
                observations.append(PairwiseCellObservation(
                    pair_id=pair_id,
                    first_dimension=first_name,
                    second_dimension=second_name,
                    first_level=first_level,
                    second_level=second_level,
                    schedule_mode=schedule_mode,
                    transition_timing=transition_timing,
                    credential_state=credential_state.value,
                    authentication_result_state=result_state.value,
                    authentication_decision=decision.status.value,
                    response_status=response.status_code,
                    fingerprint=fingerprint,
                    event_count=len(journal),
                    phase_released=phase_released,
                ))
                if schedule_mode == _PHASED and not phase_released:
                    invalid_reasons.append(f"{cell_id}:phase_not_released")

            f00 = fingerprints[("baseline", "baseline")]
            f10 = fingerprints[("variant", "baseline")]
            f01 = fingerprints[("baseline", "variant")]
            f11 = fingerprints[("variant", "variant")]
            first_effects = (f00 != f10, f01 != f11)
            second_effects = (f00 != f01, f10 != f11)
            interactions.append(PairwiseInteractionResult(
                first_name,
                second_name,
                tuple(
                    FactorialCell(a, b, fingerprints[(a, b)])
                    for a in ("baseline", "variant")
                    for b in ("baseline", "variant")
                ),
                first_effects,
                second_effects,
                first_effects[0] != first_effects[1] or second_effects[0] != second_effects[1],
            ))

        return PairwiseExperimentResult(
            schedule_mode=schedule_mode,
            interactions=tuple(interactions),
            observations=tuple(observations),
            valid=not invalid_reasons,
            invalid_reasons=tuple(sorted(set(invalid_reasons))),
        )


def build_pairwise_experiment_report(
    result: PairwiseExperimentResult,
    *,
    probe_set_id: str,
    provenance: str,
) -> dict[str, Any]:
    """Build a deterministic report with cell-level auth and schedule evidence."""
    if not isinstance(result, PairwiseExperimentResult):
        raise TypeError("result must be a PairwiseExperimentResult")
    interaction_report = build_pairwise_interaction_report(
        result.interactions,
        probe_set_id=probe_set_id,
        provenance=provenance,
    )
    interaction_report["evidence_type"] = "auth_schedule_aware_pairwise_response_interaction"
    interaction_report["schedule_mode"] = result.schedule_mode
    interaction_report["valid"] = result.valid
    interaction_report["invalid_reasons"] = list(result.invalid_reasons)
    interaction_report["cell_observations"] = [
        {
            "pair_id": item.pair_id,
            "first_dimension": item.first_dimension,
            "second_dimension": item.second_dimension,
            "first_level": item.first_level,
            "second_level": item.second_level,
            "schedule_mode": item.schedule_mode,
            "transition_timing": item.transition_timing,
            "credential_state": item.credential_state,
            "authentication_result_state": item.authentication_result_state,
            "authentication_decision": item.authentication_decision,
            "response_status": item.response_status,
            "status_code": item.fingerprint.status_code,
            "selected_headers_sha256": item.fingerprint.selected_headers_sha256,
            "body_sha256": item.fingerprint.body_sha256,
            "event_count": item.event_count,
            "phase_released": item.phase_released,
        }
        for item in result.observations
    ]
    interaction_report["interpretation_limits"] = [
        "The four factorial cells are executed as isolated synthetic runs.",
        "The concurrent mode applies transitions immediately before each probe dispatch; it does not claim simultaneous execution of the four factorial cells.",
        "Authentication and scheduling are synthetic controls around the supplied sender; this report does not establish real proxy behavior, cache-key membership, principal isolation, or a vulnerability.",
    ]
    return interaction_report


def render_pairwise_experiment_report(
    result: PairwiseExperimentResult,
    *,
    probe_set_id: str,
    provenance: str,
) -> str:
    """Render a stable JSON artifact for the orchestrated experiment."""
    return json.dumps(
        build_pairwise_experiment_report(
            result, probe_set_id=probe_set_id, provenance=provenance
        ),
        indent=2,
        sort_keys=True,
    ) + "\n"
