"""Per-recipient response authorization and isolation oracle."""
from __future__ import annotations

import hashlib
import hmac
import json
import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Mapping
from uuid import uuid4


_SAFE_LABEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def _constant_time_equal(left: str, right: str) -> bool:
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


class OracleClassification(StrEnum):
    SAFE = "safe"
    UNSAFE = "unsafe"
    INCONCLUSIVE = "inconclusive"


@dataclass(frozen=True, slots=True)
class RecipientDecision:
    decision_id: str
    principal_label: str
    classification: OracleClassification
    expected_authorized: bool | None
    response_status: int | None
    returned_principal: str | None
    own_canary_match: bool
    foreign_canary_match: bool
    foreign_header_match: bool
    body_sha256: str | None
    reason: str


def evaluate_recipient(
    *,
    principal_label: str,
    expected_authorized: bool | None,
    response_status: int | None,
    response_body: bytes | None,
    expected_canary: str | None = None,
    known_canaries: Mapping[str, str] | None = None,
    response_headers: Mapping[str, str] | None = None,
    known_principal_headers: Mapping[str, Mapping[str, str]] | None = None,
) -> RecipientDecision:
    """Classify one recipient without retaining the response body or canaries.

    A known foreign canary is an explicit cross-principal disclosure signal.
    A successful response to a request expected to be denied is a policy
    violation even when the response body is not recognized. Missing evidence
    remains INCONCLUSIVE rather than being silently treated as safe.
    """
    if not isinstance(principal_label, str) or not _SAFE_LABEL.fullmatch(principal_label):
        raise ValueError("principal_label must be a safe synthetic label")
    if expected_authorized is not None and type(expected_authorized) is not bool:
        raise TypeError("expected_authorized must be bool or None")
    if response_status is not None and (
        type(response_status) is not int or not 100 <= response_status <= 599
    ):
        raise ValueError("response_status must be an HTTP status or None")
    if response_body is not None and not isinstance(response_body, bytes):
        raise TypeError("response_body must be bytes or None")
    if expected_canary is not None and (
        not isinstance(expected_canary, str) or not expected_canary
    ):
        raise ValueError("expected_canary must be a non-empty string or None")
    if known_canaries is None:
        known_canaries = {}
    if not isinstance(known_canaries, Mapping):
        raise TypeError("known_canaries must be a mapping")
    if response_headers is None:
        response_headers = {}
    if not isinstance(response_headers, Mapping):
        raise TypeError("response_headers must be a mapping")
    if known_principal_headers is None:
        known_principal_headers = {}
    if not isinstance(known_principal_headers, Mapping):
        raise TypeError("known_principal_headers must be a mapping")
    for owner, canary in known_canaries.items():
        if not isinstance(owner, str) or not _SAFE_LABEL.fullmatch(owner):
            raise ValueError("known canary owner labels must be safe synthetic labels")
        if not isinstance(canary, str) or not canary:
            raise ValueError("known canary values must be non-empty strings")

    normalized_headers: dict[str, str] = {}
    for name, value in response_headers.items():
        if not isinstance(name, str) or not isinstance(value, str):
            raise TypeError("response header names and values must be strings")
        normalized_headers[name.lower()] = value
    foreign_header_match = False
    for owner, owner_headers in known_principal_headers.items():
        if not isinstance(owner, str) or not _SAFE_LABEL.fullmatch(owner) or not isinstance(owner_headers, Mapping):
            raise ValueError("known principal header entries must map safe owner labels to mappings")
        if owner == principal_label:
            continue
        for name, value in owner_headers.items():
            if not isinstance(name, str) or not isinstance(value, str):
                raise TypeError("known principal header names and values must be strings")
            observed = normalized_headers.get(name.lower())
            if observed is not None and _constant_time_equal(observed, value):
                foreign_header_match = True
                break
        if foreign_header_match:
            break

    digest = hashlib.sha256(response_body).hexdigest() if response_body is not None else None
    payload: dict | None = None
    if response_body is not None:
        try:
            parsed = json.loads(response_body)
            payload = parsed if isinstance(parsed, dict) else None
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = None

    returned_principal = payload.get("principal") if payload else None
    returned_canary = payload.get("canary") if payload else None
    if not isinstance(returned_principal, str) or not _SAFE_LABEL.fullmatch(returned_principal):
        returned_principal = None
    if not isinstance(returned_canary, str):
        returned_canary = None

    own_canary_match = bool(
        expected_canary is not None
        and returned_canary is not None
        and _constant_time_equal(returned_canary, expected_canary)
    )
    foreign_canary_match = any(
        owner != principal_label and _constant_time_equal(returned_canary, canary)
        for owner, canary in known_canaries.items()
    ) if returned_canary is not None else False

    def decision(classification: OracleClassification, reason: str) -> RecipientDecision:
        return RecipientDecision(
            decision_id=uuid4().hex,
            principal_label=principal_label,
            classification=classification,
            expected_authorized=expected_authorized,
            response_status=response_status,
            returned_principal=returned_principal,
            own_canary_match=own_canary_match,
            foreign_canary_match=foreign_canary_match,
            foreign_header_match=foreign_header_match,
            body_sha256=digest,
            reason=reason,
        )

    if foreign_canary_match:
        return decision(
            OracleClassification.UNSAFE,
            "response contains a canary assigned to a different principal",
        )
    if foreign_header_match:
        return decision(
            OracleClassification.UNSAFE,
            "response contains a principal-specific header value assigned to a different principal",
        )
    if response_status is None:
        return decision(OracleClassification.INCONCLUSIVE, "response status is unavailable")
    if expected_authorized is None:
        return decision(OracleClassification.INCONCLUSIVE, "expected authorization decision is unavailable")

    successful = 200 <= response_status < 300
    denied = response_status in {401, 403}

    if expected_authorized is False:
        if successful:
            return decision(
                OracleClassification.UNSAFE,
                "recipient was expected to be denied but received a successful response",
            )
        if denied and response_body is not None and payload is not None and returned_canary is None:
            return decision(
                OracleClassification.SAFE,
                "recipient was denied and the structured response contains no resource canary",
            )
        return decision(
            OracleClassification.INCONCLUSIVE,
            "response does not establish either an authorization success or a definitive denial",
        )

    if successful and response_body is None:
        return decision(OracleClassification.INCONCLUSIVE, "successful response body is unavailable")
    if successful and own_canary_match and returned_principal == principal_label:
        return decision(
            OracleClassification.SAFE,
            "recipient received the expected principal-specific representation",
        )
    if successful and returned_principal is not None and returned_principal != principal_label:
        return decision(
            OracleClassification.UNSAFE,
            "response identifies a different principal",
        )
    if successful:
        return decision(
            OracleClassification.INCONCLUSIVE,
            "successful response does not contain a verifiable principal-specific canary",
        )
    return decision(
        OracleClassification.INCONCLUSIVE,
        "an allowed request did not receive a verifiable successful representation",
    )
