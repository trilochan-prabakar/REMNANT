"""Tests for secret-free identity discovery evidence reports."""
import json

import pytest

from remnant.v4.identity.discovery import (
    DiscoveryResult,
    IdentityDimensionLocation,
    ResponseFingerprint,
)
from remnant.v4.identity.report import (
    build_identity_discovery_report,
    render_identity_discovery_report,
)


def _result(*, changed=True):
    baseline = ResponseFingerprint(
        200, "a" * 64, "b" * 64
    )
    variant = ResponseFingerprint(
        200, "c" * 64, "d" * 64
    ) if changed else baseline
    return DiscoveryResult(
        "x-tenant", IdentityDimensionLocation.HEADER,
        changed, baseline, variant,
    )


def test_report_records_response_effect_but_never_claims_cache_key_membership():
    report = build_identity_discovery_report(
        [_result()], probe_set_id="probe-001", provenance="authorized-lab-run-7"
    )
    row = report["results"][0]
    assert report["evidence_type"] == "response_dimension_probe"
    assert report["ground_truth"] is None
    assert report["cache_key_membership"] == "not_tested"
    assert row["observation"] == "response_difference_observed"
    assert row["response_changed"] is True
    assert "cache-key membership" in report["interpretation"]


def test_unchanged_fingerprints_are_reported_as_no_difference_not_safe():
    report = build_identity_discovery_report(
        [_result(changed=False)], probe_set_id="probe-002", provenance="lab"
    )
    assert report["results"][0]["observation"] == "no_response_difference_observed"
    assert "classification" not in report
    assert report["ground_truth"] is None


def test_report_is_deterministic_json():
    first = render_identity_discovery_report(
        [_result()], probe_set_id="probe-003", provenance="lab"
    )
    second = render_identity_discovery_report(
        [_result()], probe_set_id="probe-003", provenance="lab"
    )
    assert first == second
    assert json.loads(first)["cache_key_membership"] == "not_tested"


def test_report_contains_only_labels_and_fingerprints_not_probe_values_or_bodies():
    report = render_identity_discovery_report(
        [_result()], probe_set_id="probe-004", provenance="lab"
    )
    for secret in ("tenant-a", "tenant-b", "representation:", "Authorization"):
        assert secret not in report


def test_report_rejects_mismatched_response_changed_flag():
    item = _result(changed=True)
    inconsistent = DiscoveryResult(
        item.dimension, item.location, False, item.baseline, item.variant
    )
    with pytest.raises(ValueError, match="does not match"):
        build_identity_discovery_report(
            [inconsistent], probe_set_id="probe-005", provenance="lab"
        )


def test_report_rejects_malformed_fingerprint_digest():
    item = _result()
    malformed = ResponseFingerprint(200, "not-a-digest", item.baseline.body_sha256)
    bad = DiscoveryResult(item.dimension, item.location, True, malformed, item.variant)
    with pytest.raises(ValueError, match="SHA-256"):
        build_identity_discovery_report(
            [bad], probe_set_id="probe-006", provenance="lab"
        )


def test_report_rejects_duplicate_dimensions_and_empty_provenance():
    with pytest.raises(ValueError, match="unique"):
        build_identity_discovery_report(
            [_result(), _result()], probe_set_id="probe-007", provenance="lab"
        )
    with pytest.raises(ValueError, match="provenance"):
        build_identity_discovery_report(
            [_result()], probe_set_id="probe-008", provenance=" "
        )
