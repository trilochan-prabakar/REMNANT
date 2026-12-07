from __future__ import annotations

import json

import pytest

from remnant.v4.reporting.proxy_matrix import (
    build_proxy_observations,
    render_proxy_observations_jsonl,
)


def _recipient(principal: str, request_id: str) -> dict:
    return {
        "recipient": principal,
        "request_id": request_id,
        "expected_principal": principal,
        "observed_origin_request_id": f"origin-{principal}",
        "returned_principal": principal,
        "status_code": 200,
        "response_body_bytes": 20,
        "response_body_sha256": "a" * 64,
        "response_body_complete": True,
        "response_completeness_source": "httpx_buffered_response_content",
        "evidence_valid": True,
        "evidence_invalid_reasons": [],
        "expected_origin_request_ids": [f"origin-{principal}"],
        "origin_request_owners": [principal],
        "origin_to_recipient_correlation_status": "matched_expected_principal",
        "cross_principal_mismatch": False,
        "origin_canary": f"PRISM-CANARY::{principal}::origin-{principal}",
    }


def _matrix(classification: str = "safe") -> dict:
    names = ("skipper-vulnerable", "skipper-patched", "squid-7.8", "trickster-2.2.0")
    targets, identities = {}, {}
    for name in names:
        targets[name] = {"trials": [{
            "trial_id": f"{name}-trial-1",
            "classification": classification,
            "principal_count": 2,
            "origin_request_count": 2,
            "invalid_reasons": [],
            "unsafe_recipients": [],
            "invalid_recipients": [],
            "recipients": [
                _recipient("alice", f"{name}-alice"),
                _recipient("bob", f"{name}-bob"),
            ],
        }]}
        identities[name] = {
            "image": f"example/{name}:test",
            "image_id": "sha256:" + "b" * 64,
            "repository_digest": "example@sha256:" + "c" * 64,
        }
    return {"schema_version": 1, "targets": targets, "image_identities": identities}


def _source() -> dict:
    return {
        "artifact_name": "prism-cache-v4-real-proxy-matrix",
        "artifact_id": 123,
        "artifact_sha256": "d" * 64,
        "matrix_sha256": "e" * 64,
        "workflow_run_id": 456,
    }


def test_import_preserves_official_proxy_trials_without_assigning_truth():
    records = build_proxy_observations(_matrix(), source=_source())
    assert len(records) == 4
    assert all(record["evidence_type"] == "real_proxy" for record in records)
    assert all(record["ground_truth"] is None for record in records)
    assert all(record["scoring_status"] == "unlabeled_observation" for record in records)
    assert all(record["valid"] for record in records)
    assert records[0]["provenance"]["artifact_id"] == 123
    assert records[0]["proxy_image_id"].startswith("sha256:")
    recipient = records[0]["recipients"][0]
    assert recipient["origin_canary_sha256"]
    assert "origin_canary" not in recipient


def test_inconclusive_observation_remains_inconclusive_and_unlabeled():
    records = build_proxy_observations(_matrix("inconclusive"), source=_source())
    assert all(record["classification"] == "inconclusive" for record in records)
    assert all(record["ground_truth"] is None for record in records)


def test_recipient_evidence_failure_marks_observation_invalid_not_safe():
    matrix = _matrix()
    recipient = matrix["targets"]["skipper-patched"]["trials"][0]["recipients"][0]
    recipient["evidence_valid"] = False
    recipient["evidence_invalid_reasons"] = ["body_digest_missing"]
    records = build_proxy_observations(matrix, source=_source())
    patched = next(record for record in records if record["target"] == "skipper-patched")
    assert patched["valid"] is False
    assert "recipient_evidence_invalid:skipper-patched-alice" in patched["invalid_reasons"]
    assert patched["classification"] == "safe"
    assert patched["ground_truth"] is None


def test_incomplete_body_is_invalid_and_reason_is_retained():
    matrix = _matrix()
    matrix["targets"]["squid-7.8"]["trials"][0]["recipients"][0]["response_body_complete"] = False
    records = build_proxy_observations(matrix, source=_source())
    squid = next(record for record in records if record["target"] == "squid-7.8")
    assert not squid["valid"]
    assert "recipient_body_incomplete:squid-7.8-alice" in squid["invalid_reasons"]


def test_duplicate_request_ids_invalidate_trial():
    matrix = _matrix()
    recipients = matrix["targets"]["trickster-2.2.0"]["trials"][0]["recipients"]
    recipients[1]["request_id"] = recipients[0]["request_id"]
    records = build_proxy_observations(matrix, source=_source())
    trickster = next(record for record in records if record["target"] == "trickster-2.2.0")
    assert not trickster["valid"]
    assert "duplicate_recipient_request_id" in trickster["invalid_reasons"]


def test_missing_official_target_is_rejected():
    matrix = _matrix()
    del matrix["targets"]["squid-7.8"]
    with pytest.raises(ValueError, match="missing official target"):
        build_proxy_observations(matrix, source=_source())


def test_missing_provenance_is_rejected():
    source = _source()
    del source["artifact_sha256"]
    with pytest.raises(ValueError, match="source.artifact_sha256"):
        build_proxy_observations(_matrix(), source=source)


def test_jsonl_output_is_stable_and_has_no_implicit_ground_truth():
    records = build_proxy_observations(_matrix(), source=_source())
    rendered = render_proxy_observations_jsonl(records)
    decoded = [json.loads(line) for line in rendered.splitlines()]
    assert len(decoded) == 4
    assert all(item["ground_truth"] is None for item in decoded)
    assert "PRISM-CANARY::" not in rendered
    assert "origin_canary_sha256" in rendered
    assert rendered.endswith("\n")


def test_unsupported_matrix_schema_is_rejected():
    matrix = _matrix()
    matrix["schema_version"] = 2
    with pytest.raises(ValueError, match="unsupported proxy matrix schema_version"):
        build_proxy_observations(matrix, source=_source())
