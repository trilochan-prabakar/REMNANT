"""Machine-readable, non-secret reports for identity-dimension probes.

A response fingerprint difference is descriptive evidence only. It does not
establish cache-key membership, principal isolation, or a security finding.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterable
from typing import Any

from remnant.v4.identity.discovery import (
    DiscoveryResult,
    IdentityDimensionLocation,
    ResponseFingerprint,
)

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def _validate_fingerprint(value: ResponseFingerprint, label: str) -> None:
    if not isinstance(value, ResponseFingerprint):
        raise TypeError(f"{label} must be a ResponseFingerprint")
    if type(value.status_code) is not int or not 100 <= value.status_code <= 599:
        raise ValueError(f"{label}.status_code must be an HTTP status code")
    for field in ("selected_headers_sha256", "body_sha256"):
        digest = getattr(value, field)
        if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
            raise ValueError(f"{label}.{field} must be a lowercase SHA-256 digest")


def build_identity_discovery_report(
    results: Iterable[DiscoveryResult],
    *,
    probe_set_id: str,
    provenance: str,
) -> dict[str, Any]:
    """Build a deterministic report without request values or raw response data."""
    if not isinstance(probe_set_id, str) or not _SAFE_ID.fullmatch(probe_set_id):
        raise ValueError("probe_set_id must be a safe 1-128 character identifier")
    if not isinstance(provenance, str) or not provenance.strip() or len(provenance) > 512:
        raise ValueError("provenance must be a non-empty string of at most 512 characters")

    materialized = tuple(results)
    if not materialized:
        raise ValueError("at least one discovery result is required")
    if any(not isinstance(item, DiscoveryResult) for item in materialized):
        raise TypeError("results must contain DiscoveryResult values")

    names = [item.dimension for item in materialized]
    if len(names) != len(set(names)):
        raise ValueError("discovery result dimension names must be unique")

    records = []
    for item in materialized:
        if not isinstance(item.dimension, str) or not _SAFE_ID.fullmatch(item.dimension):
            raise ValueError("dimension must be a safe identifier")
        if not isinstance(item.location, IdentityDimensionLocation):
            raise TypeError("location must be an IdentityDimensionLocation")
        if type(item.response_changed) is not bool:
            raise TypeError("response_changed must be a boolean")
        _validate_fingerprint(item.baseline, "baseline")
        _validate_fingerprint(item.variant, "variant")
        observed_difference = item.baseline != item.variant
        if item.response_changed != observed_difference:
            raise ValueError("response_changed does not match the supplied fingerprints")

        records.append({
            "dimension": item.dimension,
            "location": item.location.value,
            "response_changed": observed_difference,
            "observation": (
                "response_difference_observed"
                if observed_difference else "no_response_difference_observed"
            ),
            "baseline": {
                "status_code": item.baseline.status_code,
                "selected_headers_sha256": item.baseline.selected_headers_sha256,
                "body_sha256": item.baseline.body_sha256,
            },
            "variant": {
                "status_code": item.variant.status_code,
                "selected_headers_sha256": item.variant.selected_headers_sha256,
                "body_sha256": item.variant.body_sha256,
            },
        })

    return {
        "schema_version": 1,
        "evidence_type": "response_dimension_probe",
        "probe_set_id": probe_set_id,
        "provenance": provenance,
        "ground_truth": None,
        "cache_key_membership": "not_tested",
        "interpretation": (
            "Fingerprint differences identify response-affecting dimensions "
            "under the tested requests and environment only. They do not prove "
            "cache-key membership, cache partitioning, principal isolation, "
            "or a security vulnerability."
        ),
        "results": records,
    }


def render_identity_discovery_report(
    results: Iterable[DiscoveryResult],
    *,
    probe_set_id: str,
    provenance: str,
) -> str:
    """Render a stable JSON artifact suitable for storage alongside run evidence."""
    report = build_identity_discovery_report(
        results, probe_set_id=probe_set_id, provenance=provenance
    )
    return json.dumps(report, indent=2, sort_keys=True) + "\n"


def build_pairwise_interaction_report(
    results: Iterable[Any],
    *,
    probe_set_id: str,
    provenance: str,
) -> dict[str, Any]:
    """Build a deterministic, secret-free report for 2x2 interaction probes."""
    from remnant.v4.identity.interaction import PairwiseInteractionResult

    if not isinstance(probe_set_id, str) or not _SAFE_ID.fullmatch(probe_set_id):
        raise ValueError("probe_set_id must be a safe 1-128 character identifier")
    if not isinstance(provenance, str) or not provenance.strip() or len(provenance) > 512:
        raise ValueError("provenance must be a non-empty string of at most 512 characters")
    materialized = tuple(results)
    if not materialized:
        raise ValueError("at least one pairwise interaction result is required")
    if any(not isinstance(item, PairwiseInteractionResult) for item in materialized):
        raise TypeError("results must contain PairwiseInteractionResult values")

    seen_pairs = set()
    records = []
    for item in materialized:
        if (
            not isinstance(item.first_dimension, str)
            or not _SAFE_ID.fullmatch(item.first_dimension)
            or not isinstance(item.second_dimension, str)
            or not _SAFE_ID.fullmatch(item.second_dimension)
            or item.first_dimension == item.second_dimension
        ):
            raise ValueError("pair dimensions must be distinct safe identifiers")
        pair = tuple(sorted((item.first_dimension, item.second_dimension)))
        if pair in seen_pairs:
            raise ValueError("pairwise report contains duplicate dimension pairs")
        seen_pairs.add(pair)
        if len(item.cells) != 4:
            raise ValueError("each pairwise result must contain exactly four factorial cells")
        cells = {}
        for cell in item.cells:
            if (cell.first_level, cell.second_level) in cells:
                raise ValueError("factorial cells must be unique")
            if cell.first_level not in {"baseline", "variant"} or cell.second_level not in {"baseline", "variant"}:
                raise ValueError("factorial cell levels must be baseline or variant")
            _validate_fingerprint(cell.fingerprint, "cell.fingerprint")
            cells[(cell.first_level, cell.second_level)] = cell.fingerprint
        expected = {
            ("baseline", "baseline"), ("variant", "baseline"),
            ("baseline", "variant"), ("variant", "variant"),
        }
        if set(cells) != expected:
            raise ValueError("factorial result must contain all four 2x2 cells")

        f00 = cells[("baseline", "baseline")]
        f10 = cells[("variant", "baseline")]
        f01 = cells[("baseline", "variant")]
        f11 = cells[("variant", "variant")]
        first_effects = (f00 != f10, f01 != f11)
        second_effects = (f00 != f01, f10 != f11)
        observed = first_effects[0] != first_effects[1] or second_effects[0] != second_effects[1]
        records.append({
            "first_dimension": item.first_dimension,
            "second_dimension": item.second_dimension,
            "cells": [
                {
                    "first_level": a,
                    "second_level": b,
                    "status_code": cells[(a, b)].status_code,
                    "selected_headers_sha256": cells[(a, b)].selected_headers_sha256,
                    "body_sha256": cells[(a, b)].body_sha256,
                }
                for a, b in (
                    ("baseline", "baseline"), ("variant", "baseline"),
                    ("baseline", "variant"), ("variant", "variant"),
                )
            ],
            "first_dimension_effect_changes_by_second_level": list(first_effects),
            "second_dimension_effect_changes_by_first_level": list(second_effects),
            "interaction_observed": observed,
            "observation": (
                "conditional_response_effect_observed"
                if observed else "no_conditional_response_effect_observed"
            ),
        })

    return {
        "schema_version": 1,
        "evidence_type": "pairwise_response_interaction_probe",
        "probe_set_id": probe_set_id,
        "provenance": provenance,
        "ground_truth": None,
        "cache_key_membership": "not_tested",
        "security_classification": "not_assessed",
        "interpretation": (
            "The report describes conditional response-fingerprint differences "
            "across the tested 2x2 request combinations only. It does not establish "
            "cache-key membership, cache partitioning, principal isolation, or a "
            "security vulnerability."
        ),
        "results": records,
    }


def render_pairwise_interaction_report(
    results: Iterable[Any],
    *,
    probe_set_id: str,
    provenance: str,
) -> str:
    """Render a stable JSON artifact for pairwise interaction evidence."""
    report = build_pairwise_interaction_report(
        results, probe_set_id=probe_set_id, provenance=provenance
    )
    return json.dumps(report, indent=2, sort_keys=True) + "\\n"
