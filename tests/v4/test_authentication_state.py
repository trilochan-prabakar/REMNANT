"""Tests for the V4 authentication state controller."""
import pytest

from remnant.v4.authentication.state import (
    AuthDecisionStatus,
    AuthStateController,
    AuthenticationResultState,
    CredentialState,
)
from remnant.v4.core.events import EventJournal


def test_fresh_and_cached_success_are_allowed():
    controller = AuthStateController()
    controller.register("alice")
    assert controller.evaluate("alice").status is AuthDecisionStatus.ALLOW

    controller.set_result_state("alice", AuthenticationResultState.CACHED)
    decision = controller.evaluate("alice")
    assert decision.status is AuthDecisionStatus.ALLOW
    assert decision.result_state is AuthenticationResultState.CACHED


@pytest.mark.parametrize(
    ("credential_state", "expected"),
    [
        (CredentialState.EXPIRED, AuthDecisionStatus.DENY),
        (CredentialState.REVOKED, AuthDecisionStatus.DENY),
    ],
)
def test_expired_or_revoked_credential_overrides_cached_success(credential_state, expected):
    controller = AuthStateController()
    controller.register("alice", result_state=AuthenticationResultState.CACHED)
    controller.set_credential_state("alice", credential_state)

    decision = controller.evaluate("alice")
    assert decision.status is expected
    assert decision.result_state is AuthenticationResultState.CACHED
    assert "cannot override" in decision.reason


def test_delayed_authentication_is_pending_not_allowed():
    controller = AuthStateController()
    controller.register("alice")
    controller.set_result_state("alice", AuthenticationResultState.DELAYED)

    assert controller.evaluate("alice").status is AuthDecisionStatus.PENDING


def test_failed_authentication_is_denied():
    controller = AuthStateController()
    controller.register("alice")
    controller.set_result_state("alice", AuthenticationResultState.FAILED)

    assert controller.evaluate("alice").status is AuthDecisionStatus.DENY


def test_revocation_then_new_credential_rotation_can_restore_validity():
    controller = AuthStateController()
    controller.register("alice")
    controller.set_credential_state("alice", CredentialState.REVOKED)
    controller.set_credential_state("alice", CredentialState.VALID)
    assert controller.evaluate("alice").status is AuthDecisionStatus.ALLOW


def test_invalid_state_transitions_are_rejected():
    controller = AuthStateController()
    controller.register("alice", result_state=AuthenticationResultState.FAILED)
    with pytest.raises(ValueError, match="invalid authentication-result transition"):
        controller.set_result_state("alice", AuthenticationResultState.CACHED)


def test_auth_state_events_do_not_store_credentials():
    journal = EventJournal()
    controller = AuthStateController(journal)
    controller.register("alice")
    controller.set_credential_state("alice", CredentialState.REVOKED)

    assert all("token" not in dict(event.metadata) for event in journal.snapshot())
    events = journal.snapshot()
    assert len(events) == 2  # registration and revocation; no authentication evaluation was requested
    assert all("identity_validity" in dict(event.metadata) or "change" in dict(event.metadata) for event in events)
    assert all(not any(secret in key for secret in ("token", "password", "secret")) for event in events for key, _ in event.metadata)


def test_unknown_principal_is_denied_without_implicit_registration():
    controller = AuthStateController()
    decision = controller.evaluate("unknown")
    assert decision.status is AuthDecisionStatus.DENY
    with pytest.raises(KeyError, match="not registered"):
        controller.snapshot("unknown")


def test_repeating_current_state_is_idempotent():
    controller = AuthStateController()
    controller.register("alice")
    before = len(controller.journal)
    controller.set_credential_state("alice", CredentialState.VALID)
    assert len(controller.journal) == before
