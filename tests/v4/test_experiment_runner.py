"""End-to-end tests for the reusable multi-principal experiment runner."""
import asyncio

from remnant.v4.authentication.state import (
    AuthenticationResultState,
    CredentialState,
)
from remnant.v4.core.config import V4ConfigLoader
from remnant.v4.core.runner import SyntheticExperimentRunner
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
