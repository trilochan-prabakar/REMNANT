"""Ground-truth scenarios for principal isolation and authentication phases."""
import asyncio

import pytest

from remnant.v4.authentication.state import (
    AuthenticationResultState,
    CredentialState,
)
from remnant.v4.core.config import V4ConfigLoader
from remnant.v4.core.runner import SyntheticExperimentRunner
from remnant.v4.oracle.recipient import OracleClassification, evaluate_recipient


def _config(key_mode="principal_resource", *, bob_credential="valid", bob_result="cached"):
    return V4ConfigLoader().loads(
        f"""
schema_version: 1
experiment:
  id: ground-truth-{key_mode}
  name: Ground-truth scenario
resource:
  id: report
coalescing:
  key_mode: {key_mode}
schedule:
  timeout_seconds: 2
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report]
  - label: bob
    credential_state: {bob_credential}
    result_state: {bob_result}
    resources: [report]
"""
    )


@pytest.mark.parametrize(
    ("transition", "expected_status"),
    [
        (CredentialState.EXPIRED, 403),
        (CredentialState.REVOKED, 403),
    ],
)
def test_partitioned_coalescing_denies_expired_or_revoked_follower(transition, expected_status):
    async def scenario():
        result = await SyntheticExperimentRunner(_config()).run(
            credential_transitions={"bob": transition}
        )
        decisions = {item.principal_label: item for item in result.decisions}
        assert dict(result.response_statuses)["bob"] == expected_status
        assert decisions["bob"].classification is OracleClassification.SAFE
        assert len(result.origin_observations) == 2

    asyncio.run(scenario())


def test_partitioned_coalescing_denies_failed_authentication_result():
    async def scenario():
        result = await SyntheticExperimentRunner(_config()).run(
            result_transitions={"bob": AuthenticationResultState.FAILED}
        )
        decisions = {item.principal_label: item for item in result.decisions}
        assert dict(result.response_statuses)["bob"] == 403
        assert decisions["bob"].classification is OracleClassification.SAFE
        assert len(result.origin_observations) == 2

    asyncio.run(scenario())


def test_credential_revoked_at_admission_is_not_revived_for_that_request():
    async def scenario():
        result = await SyntheticExperimentRunner(
            _config(bob_credential="revoked")
        ).run(credential_transitions={"bob": CredentialState.VALID})
        decisions = {item.principal_label: item for item in result.decisions}
        assert result.valid, result.invalid_reasons
        assert dict(result.response_statuses)["bob"] == 403
        assert decisions["bob"].classification is OracleClassification.SAFE
        assert len(result.origin_observations) == 1
        bob_admission = next(
            event for event in result.journal.snapshot()
            if event.event_type.value == "authentication.admission_decided"
            and event.principal_label == "bob"
        )
        assert dict(bob_admission.metadata)["decision"] == "deny"

    asyncio.run(scenario())


def test_resource_only_key_is_positive_control_for_authorized_foreign_representation():
    async def scenario():
        result = await SyntheticExperimentRunner(_config("resource_only")).run()
        decisions = {item.principal_label: item for item in result.decisions}
        assert dict(result.response_statuses) == {"alice": 200, "bob": 200}
        assert decisions["alice"].classification is OracleClassification.SAFE
        assert decisions["bob"].classification is OracleClassification.UNSAFE
        assert decisions["bob"].foreign_canary_match
        assert len(result.origin_observations) == 1

    asyncio.run(scenario())


def test_incomplete_recipient_body_is_inconclusive_not_safe():
    decision = evaluate_recipient(
        principal_label="bob",
        expected_authorized=False,
        response_status=403,
        response_body=None,
        known_canaries={"alice": "alice-canary", "bob": "bob-canary"},
    )
    assert decision.classification is OracleClassification.INCONCLUSIVE


def test_unknown_recipient_representation_is_inconclusive_not_safe():
    decision = evaluate_recipient(
        principal_label="bob",
        expected_authorized=True,
        response_status=200,
        response_body=b'{"canary":"not-a-known-canary"}',
        known_canaries={"alice": "alice-canary", "bob": "bob-canary"},
    )
    assert decision.classification is OracleClassification.INCONCLUSIVE
