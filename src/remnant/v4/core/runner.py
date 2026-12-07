"""Reusable orchestration for multi-principal synthetic coalescing experiments."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Mapping

import httpx

from remnant.v4.adapters.synthetic import SyntheticCoalescer
from remnant.v4.authentication.state import (
    AuthDecisionStatus, AuthStateController, AuthenticationResultState, CredentialState,
)
from remnant.v4.core.config import ScheduleMode, V4ExperimentConfig
from remnant.v4.core.events import EventJournal, EventType
from remnant.v4.origin.lab import OriginLab, OriginObservation
from remnant.v4.oracle.recipient import RecipientDecision, evaluate_recipient
from remnant.v4.scheduler.barriers import AsyncBarrier, BarrierAlreadyReleased
from remnant.v4.scheduler.cohort import CohortBarrier


@dataclass(frozen=True, slots=True)
class SyntheticExperimentResult:
    mode: str
    schedule_mode: str
    journal: EventJournal
    leader_principal: str
    follower_principals: tuple[str, ...]
    response_statuses: tuple[tuple[str, int], ...]
    decisions: tuple[RecipientDecision, ...]
    origin_observations: tuple[OriginObservation, ...]
    event_count: int
    valid: bool
    invalid_reasons: tuple[str, ...]

    @property
    def unsafe_count(self) -> int:
        return sum(item.classification.value == "unsafe" for item in self.decisions)

    @property
    def inconclusive_count(self) -> int:
        return sum(item.classification.value == "inconclusive" for item in self.decisions)


class SyntheticExperimentRunner:
    """Run a fully coordinated multi-principal synthetic experiment.

    Scheduling is independently selected by config. PHASED uses a
    key-policy-specific origin checkpoint; CONCURRENT dispatches all requests
    without an origin-phase gate. The coalescing key function is unchanged by
    either schedule mode.
    """

    def __init__(self, config: V4ExperimentConfig) -> None:
        if not isinstance(config, V4ExperimentConfig):
            raise TypeError("config must be a V4ExperimentConfig")
        self.config = config

    async def run(
        self,
        *,
        credential_transitions: Mapping[str, CredentialState] | None = None,
        result_transitions: Mapping[str, AuthenticationResultState] | None = None,
    ) -> SyntheticExperimentResult:
        config = self.config
        principal_labels = tuple(item.label for item in config.principals)
        allowed_labels = set(principal_labels)
        credential_transitions = credential_transitions or {}
        result_transitions = result_transitions or {}
        if not isinstance(credential_transitions, Mapping) or not isinstance(result_transitions, Mapping):
            raise TypeError("state transitions must be mappings")
        for label, state in credential_transitions.items():
            if label not in allowed_labels or not isinstance(state, CredentialState):
                raise ValueError("credential transitions must reference configured principals and CredentialState values")
        for label, state in result_transitions.items():
            if label not in allowed_labels or not isinstance(state, AuthenticationResultState):
                raise ValueError("result transitions must reference configured principals and AuthenticationResultState values")

        journal = EventJournal(config.experiment_id)
        auth = AuthStateController(journal)
        lab = OriginLab(journal=journal, auth_controller=auth)
        for principal in config.principals:
            auth.register(
                principal.label,
                credential_state=principal.credential_state,
                result_state=principal.result_state,
            )
            for resource in principal.resources:
                lab.grant(principal.label, resource)

        resource_id = config.resource_id
        admitted_at_start = []
        for label in principal_labels:
            credential_state, result_state = auth.snapshot(label)
            if (
                credential_state is CredentialState.VALID
                and result_state in {
                    AuthenticationResultState.FRESH,
                    AuthenticationResultState.CACHED,
                }
            ):
                admitted_at_start.append(label)
        leader_label = admitted_at_start[0] if admitted_at_start else principal_labels[0]
        followers = tuple(label for label in admitted_at_start if label != leader_label)
        barrier: AsyncBarrier | CohortBarrier | None = None
        if config.schedule_mode is ScheduleMode.PHASED and admitted_at_start:
            if config.key_mode.value == "resource_only" or len(admitted_at_start) == 1:
                barrier = AsyncBarrier(
                    "runner-hold-resource-only-leader"
                    if config.key_mode.value == "resource_only"
                    else "runner-hold-single-principal-origin"
                )
            else:
                barrier = CohortBarrier(
                    "runner-hold-principal-partitioned-cohort",
                    admitted_at_start,
                    journal=journal,
                )
            lab.attach_barrier(resource_id, barrier)
        origin_transport = httpx.ASGITransport(app=lab.create_app())
        tasks: dict[str, asyncio.Task[httpx.Response]] = {}

        async with httpx.AsyncClient(
            transport=origin_transport, base_url="http://origin.test"
        ) as origin:
            coalescer = SyntheticCoalescer(
                origin_client=origin,
                key_mode=config.key_mode,
                journal=journal,
                auth_controller=auth,
            )
            proxy_transport = httpx.ASGITransport(app=coalescer.create_app())
            async with httpx.AsyncClient(
                transport=proxy_transport, base_url="http://proxy.test"
            ) as proxy:
                try:
                    if config.schedule_mode is ScheduleMode.CONCURRENT:
                        # State transitions precede request arrival in this schedule.
                        for label, state in credential_transitions.items():
                            auth.set_credential_state(label, state)
                        for label, state in result_transitions.items():
                            auth.set_result_state(label, state)
                        for label in principal_labels:
                            tasks[label] = asyncio.create_task(
                                proxy.get(
                                    f"/resource/{resource_id}",
                                    headers={"X-REMNANT-PRINCIPAL": label},
                                )
                            )
                        responses = await asyncio.wait_for(
                            asyncio.gather(*(tasks[label] for label in principal_labels)),
                            timeout=config.timeout_seconds,
                        )
                    else:
                        if config.key_mode.value == "resource_only":
                            for label in principal_labels:
                                if label not in admitted_at_start:
                                    tasks[label] = asyncio.create_task(
                                        proxy.get(
                                            f"/resource/{resource_id}",
                                            headers={"X-REMNANT-PRINCIPAL": label},
                                        )
                                    )
                            if admitted_at_start:
                                assert isinstance(barrier, AsyncBarrier)
                                tasks[leader_label] = asyncio.create_task(
                                    proxy.get(
                                        f"/resource/{resource_id}",
                                        headers={"X-REMNANT-PRINCIPAL": leader_label},
                                    )
                                )
                                await barrier.wait_until_reached(timeout=config.timeout_seconds)
                                for count, follower in enumerate(followers, start=1):
                                    tasks[follower] = asyncio.create_task(
                                        proxy.get(
                                            f"/resource/{resource_id}",
                                            headers={"X-REMNANT-PRINCIPAL": follower},
                                        )
                                    )
                                    await coalescer.wait_for_followers(
                                        resource_id,
                                        leader_label,
                                        count=count,
                                        timeout=config.timeout_seconds,
                                    )
                            else:
                                # All requests were already launched above and
                                # are rejected at admission without reaching origin.
                                await asyncio.sleep(0)
                        else:
                            for label in principal_labels:
                                tasks[label] = asyncio.create_task(
                                    proxy.get(
                                        f"/resource/{resource_id}",
                                        headers={"X-REMNANT-PRINCIPAL": label},
                                    )
                                )
                            if len(admitted_at_start) >= 2:
                                assert isinstance(barrier, CohortBarrier)
                                await barrier.wait_for_all(timeout=config.timeout_seconds)
                            elif len(admitted_at_start) == 1:
                                assert isinstance(barrier, AsyncBarrier)
                                await barrier.wait_until_reached(timeout=config.timeout_seconds)
                            else:
                                await asyncio.sleep(0)

                        for label, state in credential_transitions.items():
                            auth.set_credential_state(label, state)
                        for label, state in result_transitions.items():
                            auth.set_result_state(label, state)
                        if barrier is not None:
                            barrier.release()
                        responses = await asyncio.wait_for(
                            asyncio.gather(*(tasks[label] for label in principal_labels)),
                            timeout=config.timeout_seconds,
                        )
                except BaseException:
                    try:
                        if barrier is not None:
                            snapshot = barrier.snapshot()
                            if not snapshot.released and not snapshot.aborted:
                                barrier.abort("experiment runner aborted before release")
                    except BarrierAlreadyReleased:
                        pass
                    for task in tasks.values():
                        if not task.done():
                            task.cancel()
                    await asyncio.gather(*tasks.values(), return_exceptions=True)
                    raise

        response_by_principal = dict(zip(principal_labels, responses, strict=True))
        known_canaries = {
            label: lab.canary_for(label, resource_id)
            for label in principal_labels
        }
        events = journal.snapshot()
        admission_by_principal = {
            event.principal_label: dict(event.metadata).get("decision")
            for event in events
            if event.event_type is EventType.AUTH_ADMISSION_DECIDED
        }
        decisions: list[RecipientDecision] = []
        for principal in config.principals:
            credential_state, result_state = auth.snapshot(principal.label)
            admission_status = admission_by_principal.get(principal.label)
            if admission_status == AuthDecisionStatus.PENDING.value:
                expected_authorized = None
            elif admission_status == AuthDecisionStatus.DENY.value:
                expected_authorized = False
            elif result_state is AuthenticationResultState.DELAYED:
                expected_authorized = None
            elif (
                credential_state in {CredentialState.EXPIRED, CredentialState.REVOKED}
                or result_state is AuthenticationResultState.FAILED
            ):
                expected_authorized = False
            else:
                expected_authorized = lab.is_authorized(principal.label, resource_id)

            response = response_by_principal[principal.label]
            decisions.append(
                evaluate_recipient(
                    principal_label=principal.label,
                    expected_authorized=expected_authorized,
                    response_status=response.status_code,
                    response_body=response.content,
                    expected_canary=known_canaries[principal.label],
                    known_canaries=known_canaries,
                    response_headers=dict(response.headers),
                )
            )

        observations = lab.observations()
        events = journal.snapshot()
        invalid_reasons = []
        observed_principals = [item.principal_label for item in observations]
        actual_follower_events = [
            event for event in events
            if event.event_type is EventType.COALESCING_FOLLOWER_JOINED
        ]
        actual_follower_principals = [event.principal_label for event in actual_follower_events]
        admission_events_by_request = {
            event.request_id: event
            for event in events
            if event.event_type is EventType.AUTH_ADMISSION_DECIDED
        }
        flight_entry_events = [
            event for event in events
            if event.event_type in {
                EventType.COALESCING_LEADER_STARTED,
                EventType.COALESCING_FOLLOWER_JOINED,
            }
        ]
        for entry in flight_entry_events:
            admission_event = admission_events_by_request.get(entry.request_id)
            if (
                admission_event is None
                or admission_event.sequence >= entry.sequence
                or admission_event.principal_label != entry.principal_label
                or dict(admission_event.metadata).get("decision") != AuthDecisionStatus.ALLOW.value
            ):
                invalid_reasons.append("flight_entry_without_prior_correlated_admission")
        admitted_principals = {
            event.principal_label
            for event in events
            if event.event_type is EventType.AUTH_ADMISSION_DECIDED
            and dict(event.metadata).get("decision") == AuthDecisionStatus.ALLOW.value
        }
        if config.key_mode.value == "principal_resource":
            if len(observations) != len(admitted_principals):
                invalid_reasons.append("origin_observation_count_mismatch")
            if sorted(observed_principals) != sorted(admitted_principals):
                invalid_reasons.append("origin_principal_correlation_mismatch")
            if actual_follower_events:
                invalid_reasons.append("coalescing_follower_evidence_mismatch")
        elif config.schedule_mode is ScheduleMode.PHASED:
            expected_followers = admitted_principals - ({leader_label} if admitted_principals else set())
            if len(observations) != (1 if admitted_principals else 0):
                invalid_reasons.append("origin_observation_count_mismatch")
            if admitted_principals and observed_principals != [leader_label]:
                invalid_reasons.append("origin_principal_correlation_mismatch")
            if not admitted_principals and observed_principals:
                invalid_reasons.append("origin_principal_correlation_mismatch")
            if sorted(actual_follower_principals) != sorted(expected_followers):
                invalid_reasons.append("coalescing_follower_evidence_mismatch")
        else:
            if len(observations) > len(admitted_principals):
                invalid_reasons.append("origin_observation_count_mismatch")
            if len(set(observed_principals)) != len(observed_principals):
                invalid_reasons.append("duplicate_origin_principal")
            if sorted(observed_principals + actual_follower_principals) != sorted(admitted_principals):
                invalid_reasons.append("origin_follower_accounting_mismatch")
        if len({item.request_id for item in observations}) != len(observations):
            invalid_reasons.append("duplicate_origin_request_id")
        for label, response in response_by_principal.items():
            if response.status_code not in {200, 403, 503}:
                invalid_reasons.append(f"unexpected_http_status:{label}")
        for decision in decisions:
            if decision.response_status is None or decision.body_sha256 is None:
                invalid_reasons.append(f"recipient_evidence_incomplete:{decision.principal_label}")

        return SyntheticExperimentResult(
            mode=config.key_mode.value,
            schedule_mode=config.schedule_mode.value,
            journal=journal,
            leader_principal=observed_principals[0] if observed_principals else leader_label,
            follower_principals=tuple(dict.fromkeys(actual_follower_principals)),
            response_statuses=tuple(
                (label, response_by_principal[label].status_code)
                for label in principal_labels
            ),
            decisions=tuple(decisions),
            origin_observations=observations,
            event_count=len(journal),
            valid=not invalid_reasons,
            invalid_reasons=tuple(sorted(set(invalid_reasons))),
        )
