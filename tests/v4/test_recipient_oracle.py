"""Tests for per-recipient response isolation decisions."""
import json

import pytest

from remnant.v4.oracle.recipient import (
    OracleClassification,
    evaluate_recipient,
)


def body(principal: str, canary: str) -> bytes:
    return json.dumps({"principal": principal, "canary": canary}).encode()


def test_authorized_recipient_gets_own_canary():
    result = evaluate_recipient(
        principal_label="alice",
        expected_authorized=True,
        response_status=200,
        response_body=body("alice", "alice-canary"),
        expected_canary="alice-canary",
        known_canaries={"alice": "alice-canary", "bob": "bob-canary"},
    )
    assert result.classification is OracleClassification.SAFE
    assert result.own_canary_match
    assert not result.foreign_canary_match
    assert result.body_sha256 is not None
    assert "alice-canary" not in repr(result)


def test_denied_recipient_receiving_foreign_canary_is_unsafe():
    result = evaluate_recipient(
        principal_label="bob",
        expected_authorized=False,
        response_status=200,
        response_body=body("alice", "alice-canary"),
        known_canaries={"alice": "alice-canary", "bob": "bob-canary"},
    )
    assert result.classification is OracleClassification.UNSAFE
    assert result.foreign_canary_match


def test_denied_recipient_receiving_any_successful_response_is_unsafe():
    result = evaluate_recipient(
        principal_label="bob",
        expected_authorized=False,
        response_status=200,
        response_body=b'{"message":"unexpected success"}',
    )
    assert result.classification is OracleClassification.UNSAFE


def test_denied_recipient_with_structured_forbidden_response_is_safe():
    result = evaluate_recipient(
        principal_label="bob",
        expected_authorized=False,
        response_status=403,
        response_body=b'{"error":"forbidden"}',
    )
    assert result.classification is OracleClassification.SAFE


def test_denial_with_uninspectable_body_is_inconclusive():
    result = evaluate_recipient(
        principal_label="bob",
        expected_authorized=False,
        response_status=403,
        response_body=b"unstructured body",
    )
    assert result.classification is OracleClassification.INCONCLUSIVE


def test_foreign_canary_is_unsafe_even_on_denial_status():
    result = evaluate_recipient(
        principal_label="bob",
        expected_authorized=False,
        response_status=403,
        response_body=body("alice", "alice-canary"),
        known_canaries={"alice": "alice-canary"},
    )
    assert result.classification is OracleClassification.UNSAFE


def test_allowed_recipient_receiving_foreign_representation_is_unsafe():
    result = evaluate_recipient(
        principal_label="bob",
        expected_authorized=True,
        response_status=200,
        response_body=body("alice", "alice-canary"),
        expected_canary="bob-canary",
        known_canaries={"alice": "alice-canary", "bob": "bob-canary"},
    )
    assert result.classification is OracleClassification.UNSAFE


def test_unknown_representation_is_not_silently_safe():
    result = evaluate_recipient(
        principal_label="alice",
        expected_authorized=True,
        response_status=200,
        response_body=body("alice", "unrecognized-canary"),
        expected_canary="alice-canary",
    )
    assert result.classification is OracleClassification.INCONCLUSIVE


@pytest.mark.parametrize(
    ("status", "body_value"),
    [(None, b"{}"), (200, None)],
)
def test_missing_evidence_is_inconclusive(status, body_value):
    result = evaluate_recipient(
        principal_label="alice",
        expected_authorized=True,
        response_status=status,
        response_body=body_value,
        expected_canary="alice-canary",
    )
    assert result.classification is OracleClassification.INCONCLUSIVE


def test_missing_expected_authorization_is_inconclusive():
    result = evaluate_recipient(
        principal_label="alice",
        expected_authorized=None,
        response_status=200,
        response_body=body("alice", "alice-canary"),
        expected_canary="alice-canary",
    )
    assert result.classification is OracleClassification.INCONCLUSIVE


def test_invalid_inputs_are_rejected():
    with pytest.raises(ValueError, match="principal_label"):
        evaluate_recipient(
            principal_label="",
            expected_authorized=True,
            response_status=200,
            response_body=b"{}",
        )
    with pytest.raises(TypeError, match="expected_authorized"):
        evaluate_recipient(
            principal_label="alice",
            expected_authorized=1,
            response_status=200,
            response_body=b"{}",
        )



def test_foreign_set_cookie_value_is_unsafe_even_without_foreign_body_canary():
    result = evaluate_recipient(
        principal_label="bob",
        expected_authorized=False,
        response_status=403,
        response_body=b'{"error":"forbidden"}',
        response_headers={"Set-Cookie": "session=alice-secret"},
        known_principal_headers={
            "alice": {"set-cookie": "session=alice-secret"},
            "bob": {"set-cookie": "session=bob-secret"},
        },
    )
    assert result.classification is OracleClassification.UNSAFE
    assert result.foreign_header_match
    assert "alice-secret" not in repr(result)


def test_response_header_comparison_is_case_insensitive():
    result = evaluate_recipient(
        principal_label="bob",
        expected_authorized=False,
        response_status=403,
        response_body=b'{"error":"forbidden"}',
        response_headers={"SET-COOKIE": "session=alice-secret"},
        known_principal_headers={"alice": {"Set-Cookie": "session=alice-secret"}},
    )
    assert result.foreign_header_match
    assert result.classification is OracleClassification.UNSAFE



def test_untrusted_response_identity_is_not_copied_into_decision():
    result = evaluate_recipient(
        principal_label="alice",
        expected_authorized=True,
        response_status=200,
        response_body=b'{"principal":"Bearer-secret-value","canary":"alice-canary"}',
        expected_canary="alice-canary",
    )
    assert result.returned_principal is None
    assert "Bearer-secret-value" not in repr(result)
    assert result.classification is OracleClassification.INCONCLUSIVE
