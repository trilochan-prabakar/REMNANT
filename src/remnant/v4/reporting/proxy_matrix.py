"""Import real-proxy matrix trials as provenance-preserving, unlabeled observations.

These records deliberately do not contain ground_truth: a proxy version or an
observed SAFE/INCONCLUSIVE classification is not a source of ground truth.
"""
from __future__ import annotations

import hashlib
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

OFFICIAL_TARGETS = (
    "skipper-vulnerable",
    "skipper-patched",
    "squid-7.8",
    "trickster-2.2.0",
)
CLASSIFICATIONS = {"safe", "unsafe", "inconclusive"}


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _recipient_observation(recipient: Any, *, context: str) -> dict[str, Any]:
    if not isinstance(recipient, dict):
        raise ValueError(f"{context}: recipient must be an object")
    for field in ("recipient", "request_id", "expected_principal",
                  "origin_to_recipient_correlation_status"):
        _required_text(recipient.get(field), f"{context}.{field}")
    return {
        "recipient": recipient["recipient"],
        "request_id": recipient["request_id"],
        "expected_principal": recipient["expected_principal"],
        "observed_origin_request_id": recipient.get("observed_origin_request_id"),
        "returned_principal": recipient.get("returned_principal"),
        "status_code": recipient.get("status_code"),
        "response_body_bytes": recipient.get("response_body_bytes"),
        "response_body_sha256": recipient.get("response_body_sha256"),
        "response_body_complete": recipient.get("response_body_complete"),
        "response_completeness_source": recipient.get("response_completeness_source"),
        "evidence_valid": recipient.get("evidence_valid"),
        "evidence_invalid_reasons": recipient.get("evidence_invalid_reasons", []),
        "expected_origin_request_ids": recipient.get("expected_origin_request_ids", []),
        "origin_request_owners": recipient.get("origin_request_owners", []),
        "origin_to_recipient_correlation_status": recipient["origin_to_recipient_correlation_status"],
        "cross_principal_mismatch": recipient.get("cross_principal_mismatch"),
        # New artifacts carry only a one-way canary digest. Accept legacy raw
        # values for retained artifacts, but never re-export their raw value.
        "origin_canary_sha256": recipient.get("origin_canary_sha256") or (
            hashlib.sha256(recipient["origin_canary"].encode("utf-8")).hexdigest()
            if isinstance(recipient.get("origin_canary"), str) else None
        ),
    }


def build_proxy_observations(
    matrix: Mapping[str, Any], *, source: Mapping[str, Any]
) -> tuple[dict[str, Any], ...]:
    """Normalize official-release trials without assigning ground-truth labels."""
    if not isinstance(matrix, Mapping):
        raise TypeError("matrix must be a mapping")
    if matrix.get("schema_version") != 1:
        raise ValueError("unsupported proxy matrix schema_version")
    targets = matrix.get("targets")
    identities = matrix.get("image_identities")
    if not isinstance(targets, Mapping) or not isinstance(identities, Mapping):
        raise ValueError("matrix must contain targets and image_identities objects")

    required_source = (
        "artifact_name", "artifact_id", "artifact_sha256",
        "matrix_sha256", "workflow_run_id",
    )
    provenance = {key: source.get(key) for key in required_source}
    for key, value in provenance.items():
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValueError(f"source.{key} is required")
    provenance["matrix_schema_version"] = matrix["schema_version"]

    observations: list[dict[str, Any]] = []
    for target_name in OFFICIAL_TARGETS:
        target = targets.get(target_name)
        identity = identities.get(target_name)
        if not isinstance(target, Mapping):
            raise ValueError(f"missing official target {target_name!r}")
        if not isinstance(identity, Mapping):
            raise ValueError(f"missing image identity for {target_name!r}")
        image = _required_text(identity.get("image"), f"{target_name}.image")
        image_id = _required_text(identity.get("image_id"), f"{target_name}.image_id")
        trials = target.get("trials")
        if not isinstance(trials, list) or not trials:
            raise ValueError(f"{target_name}.trials must be a non-empty list")

        for trial in trials:
            if not isinstance(trial, Mapping):
                raise ValueError(f"{target_name}: each trial must be an object")
            trial_id = _required_text(trial.get("trial_id"), f"{target_name}.trial_id")
            classification = trial.get("classification")
            if classification not in CLASSIFICATIONS:
                raise ValueError(f"{trial_id}: unsupported classification")
            recipients_raw = trial.get("recipients")
            if not isinstance(recipients_raw, list) or not recipients_raw:
                raise ValueError(f"{trial_id}: recipients must be a non-empty list")
            recipients = tuple(
                _recipient_observation(item, context=f"{trial_id}.recipients[{index}]")
                for index, item in enumerate(recipients_raw)
            )
            invalid_reasons = list(trial.get("invalid_reasons") or [])
            for item in recipients:
                if item["evidence_valid"] is not True:
                    invalid_reasons.append(f"recipient_evidence_invalid:{item['request_id']}")
                if item["response_body_complete"] is not True:
                    invalid_reasons.append(f"recipient_body_incomplete:{item['request_id']}")
                if not item["observed_origin_request_id"]:
                    invalid_reasons.append(f"missing_origin_correlation:{item['request_id']}")
                if not item["origin_to_recipient_correlation_status"]:
                    invalid_reasons.append(f"missing_correlation_status:{item['request_id']}")
                for reason in item["evidence_invalid_reasons"] or []:
                    invalid_reasons.append(f"recipient:{item['request_id']}:{reason}")
            expected_count = trial.get("principal_count")
            if isinstance(expected_count, int) and not isinstance(expected_count, bool):
                if expected_count != len(recipients):
                    invalid_reasons.append("recipient_count_does_not_match_principal_count")
            if len({item["request_id"] for item in recipients}) != len(recipients):
                invalid_reasons.append("duplicate_recipient_request_id")
            observations.append({
                "observation_id": f"{target_name}:{trial_id}",
                "scenario_id": "private-no-store-cross-principal-matrix",
                "evidence_type": "real_proxy",
                "target": target_name,
                "proxy_image": image,
                "proxy_image_id": image_id,
                "proxy_repository_digest": identity.get("repository_digest"),
                "classification": classification,
                "valid": not invalid_reasons,
                "invalid_reasons": sorted(set(invalid_reasons)),
                "scoring_status": "unlabeled_observation",
                "ground_truth": None,
                "trial_summary": {
                    "principal_count": trial.get("principal_count"),
                    "origin_request_count": trial.get("origin_request_count"),
                    "recipient_count": len(recipients),
                    "unsafe_recipients": trial.get("unsafe_recipients", []),
                    "invalid_recipients": trial.get("invalid_recipients", []),
                },
                "recipients": list(recipients),
                "provenance": {
                    **provenance,
                    "target_trial_id": trial_id,
                },
            })
    return tuple(observations)


def import_proxy_matrix(
    path: str | Path, *, source: Mapping[str, Any]
) -> tuple[dict[str, Any], ...]:
    with Path(path).open("r", encoding="utf-8") as stream:
        matrix = json.load(stream)
    return build_proxy_observations(matrix, source=source)


def render_proxy_observations_jsonl(
    observations: tuple[dict[str, Any], ...]
) -> str:
    """Serialize normalized observations as deterministic JSON Lines."""
    if not observations:
        raise ValueError("cannot serialize an empty proxy observation set")
    return "".join(
        json.dumps(item, sort_keys=True, separators=(",", ":")) + "\n"
        for item in observations
    )
