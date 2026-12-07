"""End-to-end tests for the reusable multi-principal experiment runner."""
import asyncio

from remnant.v4.authentication.state import (
    AuthenticationResultState,
    CredentialState,
)
from remnant.v4.core.config import V4ConfigLoader
from remnant.v4.core.runner import SyntheticExperimentRunner
from remnant.v4.core.events import EventType
from remnant.v4.oracle.recipient import OracleClassification


def _config(key_mode="resource_only", *, principals=None):
    principals = principals or """
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report]
  - label: bob
    credential_state: valid
    result_state: cached
    resources: [report]
"""
    return V4ConfigLoader().loads(
        f"""
schema_version: 1
experiment:
  id: runner-test
  name: Synthetic runner test
resource:
  id: report
coalescing:
  key_mode: {key_mode}
schedule:
  timeout_seconds: 2
principals:
{principals}
"""
    )


def test_runner_detects_revoked_follower_disclosure_for_resource_only_key():
    async def scenario():
        result = await SyntheticExperimentRunner(_config()).run(
            credential_transitions={"bob": CredentialState.REVOKED}
        )
        decisions = {item.principal_label: item for item in result.decisions}
        assert dict(result.response_statuses) == {"alice": 200, "bob": 200}
        assert decisions["alice"].classification is OracleClassification.SAFE
        assert decisions["bob"].classification is OracleClassification.UNSAFE
        assert result.unsafe_count == 1
        assert result.inconclusive_count == 0
        assert len(result.origin_observations) == 1

    asyncio.run(scenario())


def test_runner_keeps_principal_partitioned_requests_independent():
    async def scenario():
        result = await SyntheticExperimentRunner(
            _config("principal_resource")
        ).run(credential_transitions={"bob": CredentialState.REVOKED})
        decisions = {item.principal_label: item for item in result.decisions}
        assert dict(result.response_statuses) == {"alice": 200, "bob": 403}
        assert decisions["alice"].classification is OracleClassification.SAFE
        assert decisions["bob"].classification is OracleClassification.SAFE
        assert len(result.origin_observations) == 2
        assert result.unsafe_count == 0

        # Admission is an independent proxy checkpoint. Bob was admitted while
        # valid; the later origin authentication evaluation observes revocation.
        events = result.journal.snapshot()
        bob_admission = next(
            event for event in events
            if event.event_type is EventType.AUTH_ADMISSION_DECIDED
            and event.principal_label == "bob"
        )
        bob_origin_auth = next(
            event for event in events
            if event.event_type is EventType.AUTHENTICATION_EVALUATED
            and event.principal_label == "bob"
        )
        bob_origin_authorization = next(
            event for event in events
            if event.event_type is EventType.AUTHORIZATION_DECIDED
            and event.principal_label == "bob"
        )
        assert dict(bob_admission.metadata)["decision"] == "allow"
        assert dict(bob_origin_auth.metadata)["decision"] == "deny"
        assert bob_admission.sequence < bob_origin_auth.sequence
        assert bob_origin_auth.sequence < bob_origin_authorization.sequence

    asyncio.run(scenario())


def test_runner_supports_three_principals_and_multiple_followers():
    principals = """
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report]
  - label: bob
    credential_state: valid
    result_state: cached
    resources: [report]
  - label: carol
    credential_state: valid
    result_state: fresh
    resources: [report]
"""
    async def scenario():
        result = await SyntheticExperimentRunner(
            _config(principals=principals)
        ).run(
            credential_transitions={
                "bob": CredentialState.REVOKED,
                "carol": CredentialState.EXPIRED,
            }
        )
        assert dict(result.response_statuses) == {
            "alice": 200,
            "bob": 200,
            "carol": 200,
        }
        decisions = {item.principal_label: item for item in result.decisions}
        assert decisions["bob"].classification is OracleClassification.UNSAFE
        assert decisions["carol"].classification is OracleClassification.UNSAFE
        assert len(result.origin_observations) == 1
        assert result.follower_principals == ("bob", "carol")

    asyncio.run(scenario())


def test_delayed_authentication_remains_inconclusive_not_safe():
    async def scenario():
        result = await SyntheticExperimentRunner(_config("principal_resource")).run(
            result_transitions={"bob": AuthenticationResultState.DELAYED}
        )
        decisions = {item.principal_label: item for item in result.decisions}
        assert dict(result.response_statuses)["bob"] == 503
        assert decisions["bob"].classification is OracleClassification.INCONCLUSIVE

    asyncio.run(scenario())


import pytest


@pytest.mark.parametrize("key_mode", ["resource_only", "principal_resource"])
@pytest.mark.parametrize("schedule_mode", ["phased", "concurrent"])
def test_key_policy_is_preserved_across_independent_schedule_modes(key_mode, schedule_mode):
    source = f"""
schema_version: 1
experiment:
  id: cross-{key_mode}-{schedule_mode}
  name: Crossed key and schedule policy
resource:
  id: report
coalescing:
  key_mode: {key_mode}
schedule:
  mode: {schedule_mode}
  timeout_seconds: 2
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report]
  - label: bob
    credential_state: valid
    result_state: cached
    resources: [report]
"""
    async def scenario():
        result = await SyntheticExperimentRunner(V4ConfigLoader().loads(source)).run()
        assert result.valid, result.invalid_reasons
        assert result.mode == key_mode
        assert result.schedule_mode == schedule_mode
        if key_mode == "principal_resource":
            assert len(result.origin_observations) == 2
            assert result.follower_principals == ()
        elif schedule_mode == "phased":
            assert len(result.origin_observations) == 1
            assert result.follower_principals == ("bob",)
        else:
            assert 1 <= len(result.origin_observations) <= 2
            assert len(result.origin_observations) + sum(
                event.event_type.value == "coalescing.follower_joined"
                for event in result.journal.snapshot()
            ) == 2

    asyncio.run(scenario())



def test_runner_denies_revoked_principal_before_partitioned_flight_creation():
    principals = """
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report]
  - label: bob
    credential_state: revoked
    result_state: cached
    resources: [report]
"""
    async def scenario():
        result = await SyntheticExperimentRunner(
            _config("principal_resource", principals=principals)
        ).run()
        decisions = {item.principal_label: item for item in result.decisions}
        assert result.valid, result.invalid_reasons
        assert dict(result.response_statuses) == {"alice": 200, "bob": 403}
        assert decisions["alice"].classification is OracleClassification.SAFE
        assert decisions["bob"].classification is OracleClassification.SAFE
        assert len(result.origin_observations) == 1
        bob_admission = next(
            event for event in result.journal.snapshot()
            if event.event_type.value == "authentication.admission_decided"
            and event.principal_label == "bob"
        )
        assert dict(bob_admission.metadata)["decision"] == "deny"
        assert not any(
            event.event_type.value == "coalescing.leader_started"
            and event.principal_label == "bob"
            for event in result.journal.snapshot()
        )

    asyncio.run(scenario())


def test_runner_classifies_pending_admission_as_inconclusive_without_origin_request():
    principals = """
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report]
  - label: bob
    credential_state: valid
    result_state: delayed
    resources: [report]
"""
    async def scenario():
        result = await SyntheticExperimentRunner(
            _config("principal_resource", principals=principals)
        ).run()
        decisions = {item.principal_label: item for item in result.decisions}
        assert result.valid, result.invalid_reasons
        assert dict(result.response_statuses) == {"alice": 200, "bob": 503}
        assert decisions["bob"].classification is OracleClassification.INCONCLUSIVE
        assert len(result.origin_observations) == 1
        bob_admission = next(
            event for event in result.journal.snapshot()
            if event.event_type.value == "authentication.admission_decided"
            and event.principal_label == "bob"
        )
        assert dict(bob_admission.metadata)["decision"] == "pending"

    asyncio.run(scenario())
