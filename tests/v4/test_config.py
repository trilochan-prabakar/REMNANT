"""Tests for strict, secret-free V4 experiment configuration."""
import pytest

from remnant.v4.core.config import ConfigFormatError, V4ConfigLoader
from remnant.v4.adapters.synthetic import CoalescingKeyMode


VALID = """
schema_version: 1
experiment:
  id: auth-transition-demo
  name: Authentication transition during coalescing
resource:
  id: report-1
coalescing:
  key_mode: resource_only
schedule:
  timeout_seconds: 5
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report-1]
  - label: bob
    credential_state: valid
    result_state: cached
    resources: [report-1]
"""


def test_loader_builds_canonical_configuration_and_digest():
    loader = V4ConfigLoader()
    config = loader.loads(VALID)
    assert config.experiment_id == "auth-transition-demo"
    assert config.key_mode is CoalescingKeyMode.RESOURCE_ONLY
    assert config.principals[1].result_state.value == "cached"
    assert len(config.sha256) == 64
    assert config.sha256 == loader.loads(VALID).sha256


def test_loader_rejects_unknown_root_or_nested_keys():
    with pytest.raises(ConfigFormatError, match="unsupported keys"):
        V4ConfigLoader().loads(VALID + "unexpected: true\n")

    bad = VALID.replace("key_mode: resource_only", "key_mode: resource_only\n  target_url: https://example.test")
    with pytest.raises(ConfigFormatError, match="unsupported keys"):
        V4ConfigLoader().loads(bad)


def test_loader_rejects_duplicate_yaml_mapping_keys():
    duplicate = VALID.replace("id: auth-transition-demo", "id: auth-transition-demo\n  id: duplicate")
    with pytest.raises(ConfigFormatError, match="duplicate YAML mapping key"):
        V4ConfigLoader().loads(duplicate)


@pytest.mark.parametrize("timeout", ["0", "61", "NaN", "true"])
def test_loader_rejects_invalid_timeouts(timeout):
    bad = VALID.replace("timeout_seconds: 5", f"timeout_seconds: {timeout}")
    with pytest.raises(ConfigFormatError, match="timeout_seconds"):
        V4ConfigLoader().loads(bad)


def test_loader_rejects_duplicate_or_unsafe_principal_labels():
    duplicate = VALID.replace("label: bob", "label: alice")
    with pytest.raises(ConfigFormatError, match="duplicate principal"):
        V4ConfigLoader().loads(duplicate)

    unsafe = VALID.replace("label: alice", "label: Bearer secret")
    with pytest.raises(ConfigFormatError, match="safe"):
        V4ConfigLoader().loads(unsafe)


def test_loader_rejects_unknown_authentication_states():
    bad = VALID.replace("result_state: cached", "result_state: accepted-with-token")
    with pytest.raises(ConfigFormatError, match="result_state"):
        V4ConfigLoader().loads(bad)


def test_loader_requires_resource_assignment():
    bad = VALID.replace("resources: [report-1]", "resources: [other-report]", 2)
    with pytest.raises(ConfigFormatError, match="assigned to at least one principal"):
        V4ConfigLoader().loads(bad)


def test_loader_rejects_too_few_principals():
    bad = VALID.split("  - label: bob")[0]
    with pytest.raises(ConfigFormatError, match="between 2 and 16"):
        V4ConfigLoader().loads(bad)


def test_schedule_mode_is_independent_and_defaults_to_phased():
    loader = V4ConfigLoader()
    phased = loader.loads(VALID)
    concurrent = loader.loads(VALID.replace(
        "schedule:\n  timeout_seconds: 5",
        "schedule:\n  mode: concurrent\n  timeout_seconds: 5",
    ))
    assert phased.schedule_mode.value == "phased"
    assert concurrent.schedule_mode.value == "concurrent"
    assert phased.key_mode is concurrent.key_mode
    assert phased.sha256 != concurrent.sha256


@pytest.mark.parametrize("mode", ["unknown", "uncontrolled-ish", ""])
def test_loader_rejects_unsupported_schedule_modes(mode):
    bad = VALID.replace(
        "schedule:\n  timeout_seconds: 5",
        f"schedule:\n  mode: {mode}\n  timeout_seconds: 5",
    )
    with pytest.raises(ConfigFormatError, match="schedule.mode"):
        V4ConfigLoader().loads(bad)



def test_loader_does_not_echo_sensitive_text_from_malformed_yaml():
    secret_marker = "SYNTHETIC_SECRET_SHOULD_NOT_APPEAR"
    malformed = f"schema_version: [{secret_marker}\n"
    with pytest.raises(ConfigFormatError) as captured:
        V4ConfigLoader().loads(malformed)
    assert secret_marker not in str(captured.value)
    assert captured.value.__cause__ is None
    assert "line" in str(captured.value)
