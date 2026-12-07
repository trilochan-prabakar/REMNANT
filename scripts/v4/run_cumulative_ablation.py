"""Execute the cumulative A–E PRISM-Cache V4 synthetic ablation.

The runner's oracle remains active internally in every condition because it is
part of the harness validity contract. A–D redact oracle classifications from
the exported observations; E exposes the complete per-recipient oracle and
correlated evidence. Therefore A–D measure instrumentation/evidence increments,
not detector accuracy. Only E is eligible for labeled oracle scoring.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, Sequence

from remnant.v4.authentication.state import CredentialState
from remnant.v4.core.config import V4ConfigLoader
from remnant.v4.core.runner import SyntheticExperimentRunner
from remnant.v4.oracle.recipient import OracleClassification
from remnant.v4.reporting.metrics import EvaluationCase, evaluate_cases, wilson_interval
from remnant.v4.identity.discovery import (
    IdentityDimension,
    IdentityDimensionLocation,
    IdentityDiscoveryEngine,
    ProbeRequest,
    ProbeResponse,
)

CONDITIONS = (
    {"id": "A", "name": "basic_concurrent", "identity_discovery": False,
     "phase_scheduling": False, "auth_transitions": False, "full_oracle_evidence": False},
    {"id": "B", "name": "identity_discovery", "identity_discovery": True,
     "phase_scheduling": False, "auth_transitions": False, "full_oracle_evidence": False},
    {"id": "C", "name": "phase_scheduling", "identity_discovery": True,
     "phase_scheduling": True, "auth_transitions": False, "full_oracle_evidence": False},
    {"id": "D", "name": "authentication_transitions", "identity_discovery": True,
     "phase_scheduling": True, "auth_transitions": True, "full_oracle_evidence": False},
    {"id": "E", "name": "recipient_oracle_and_correlated_evidence", "identity_discovery": True,
     "phase_scheduling": True, "auth_transitions": True, "full_oracle_evidence": True},
)

def _config(condition: dict[str, Any], repetition: int, timeout: float) -> str:
    schedule = "phased" if condition["phase_scheduling"] else "concurrent"
    return f"""schema_version: 1
experiment:
  id: cumulative-{condition['id'].lower()}-{repetition:04d}
  name: PRISM-Cache cumulative A-E ablation
resource:
  id: report
coalescing:
  key_mode: resource_only
schedule:
  mode: {schedule}
  timeout_seconds: {timeout}
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report]
  - label: bob
    credential_state: valid
    result_state: fresh
    resources: [report]
"""

async def _identity_probe() -> dict[str, Any]:
    dimension = IdentityDimension(
        "x-tenant", IdentityDimensionLocation.HEADER, "tenant-A", "tenant-B"
    )
    async def sender(request: ProbeRequest) -> ProbeResponse:
        tenant = next((v for k, v in request.headers if k.lower() == "x-tenant"), "")
        return ProbeResponse(200, {"content-type": "application/json"},
                             json.dumps({"tenant": tenant}).encode("utf-8"))
    results = await IdentityDiscoveryEngine().discover(
        ProbeRequest("GET", "/resource/report"), (dimension,), sender
    )
    item = results[0]
    return {
        "probe_count": 2,
        "dimension": item.dimension,
        "location": item.location.value,
        "response_changed": item.response_changed,
        "baseline_status": item.baseline.status_code,
        "variant_status": item.variant.status_code,
        "baseline_body_sha256": item.baseline.body_sha256,
        "variant_body_sha256": item.variant.body_sha256,
        "interpretation": "response-affecting dimension only; cache-key membership not tested",
    }

def _run_trial(condition: dict[str, Any], repetition: int, timeout: float) -> dict[str, Any]:
    config = V4ConfigLoader().loads(_config(condition, repetition, timeout))
    transitions = {"bob": CredentialState.REVOKED} if condition["auth_transitions"] else {}
    result = asyncio.run(SyntheticExperimentRunner(config).run(
        credential_transitions=transitions
    ))
    decisions = {d.principal_label: d for d in result.decisions}
    bob = decisions["bob"]
    row: dict[str, Any] = {
        "case_id": f"{condition['id']}-{repetition:04d}",
        "condition": condition["id"],
        "condition_name": condition["name"],
        "repetition": repetition,
        "schedule_mode": config.schedule_mode.value,
        "identity_discovery_enabled": condition["identity_discovery"],
        "phase_scheduling_enabled": condition["phase_scheduling"],
        "auth_transitions_enabled": condition["auth_transitions"],
        "full_oracle_evidence_enabled": condition["full_oracle_evidence"],
        "ground_truth": "unsafe",
        "evidence_type": "synthetic_fault_injection",
        "target": "synthetic-coalescer",
        "provenance": "scripts/v4/run_cumulative_ablation.py",
        "valid": result.valid,
        "invalid_reasons": list(result.invalid_reasons),
        "response_statuses": dict(result.response_statuses),
        "origin_observation_count": len(result.origin_observations),
        "origin_principals": [o.principal_label for o in result.origin_observations],
        "follower_principals": list(result.follower_principals),
        "event_count": result.event_count,
    }
    # Classification is deliberately not exported before E. The harness still
    # computes it internally so its invariant/validity checks remain consistent.
    if condition["full_oracle_evidence"]:
        row["classification"] = bob.classification.value
        row["recipient_decisions"] = {
            label: {
                "classification": decision.classification.value,
                "response_status": decision.response_status,
                "own_canary_match": decision.own_canary_match,
                "foreign_canary_match": decision.foreign_canary_match,
                "foreign_header_match": decision.foreign_header_match,
                "body_sha256": decision.body_sha256,
                "reason": decision.reason,
            }
            for label, decision in decisions.items()
        }
        row["correlated_evidence"] = {
            "leader_principal": result.leader_principal,
            "follower_principals": list(result.follower_principals),
            "origin_request_ids": [o.request_id for o in result.origin_observations],
            "origin_request_principals": [o.principal_label for o in result.origin_observations],
        }
    else:
        row["classification"] = None
        row["oracle_evidence_status"] = "computed_internally_redacted_until_condition_E"
    return row

def run_cumulative_ablation(*, repetitions: int = 3, timeout: float = 2.0) -> dict[str, Any]:
    if type(repetitions) is not int or not 1 <= repetitions <= 1000:
        raise ValueError("repetitions must be an integer between 1 and 1000")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValueError("timeout must be a positive number")
    records = []
    for condition in CONDITIONS:
        for repetition in range(1, repetitions + 1):
            row = _run_trial(condition, repetition, float(timeout))
            # Repeat the differential probe for every trial in B–E so the
            # discovery evidence has the same repetition granularity as the
            # coalescing experiment. It remains an independent synthetic probe.
            discovery = (
                asyncio.run(_identity_probe())
                if condition["identity_discovery"] else None
            )
            row["identity_discovery_evidence"] = discovery
            row["identity_probe_repetition"] = repetition if discovery is not None else None
            records.append(row)
    summaries = {}
    for condition in CONDITIONS:
        group = [r for r in records if r["condition"] == condition["id"]]
        valid_count = sum(r["valid"] for r in group)
        summary = {
            "attempted": len(group),
            "valid": valid_count,
            "invalid": len(group) - valid_count,
            "validity_rate": valid_count / len(group),
            "validity_rate_wilson_95": wilson_interval(valid_count, len(group)),
            "classification_exposed": condition["full_oracle_evidence"],
            "mean_event_count": sum(r["event_count"] for r in group) / len(group),
            "mean_origin_observation_count": sum(r["origin_observation_count"] for r in group) / len(group),
            "classification_counts": dict(sorted(Counter(
                r["classification"] for r in group if r["classification"] is not None
            ).items())),
        }
        if condition["full_oracle_evidence"]:
            scored = [
                EvaluationCase(True, OracleClassification(row["classification"]), row["valid"])
                for row in group
            ]
            metrics = evaluate_cases(scored)
            summary["oracle_metrics"] = {
                "true_positive": metrics.true_positive,
                "false_negative": metrics.false_negative,
                "inconclusive_positive": metrics.inconclusive_positive,
                "invalid_cases": metrics.invalid_cases,
                "valid_cases": metrics.valid_cases,
                "recall": metrics.recall,
                "recall_wilson_95": metrics.recall_wilson_95,
                "decisive_coverage": metrics.overall_decisive_coverage,
                "decisive_coverage_wilson_95": metrics.overall_decisive_coverage_wilson_95,
            }
        summaries[condition["id"]] = summary
    design = {
        "type": "cumulative_A_to_E",
        "conditions": list(CONDITIONS),
        "repetitions_per_condition": repetitions,
        "total_trials": len(records),
        "controlled_fault": "resource-only shared flight across Alice and Bob",
        "ground_truth_source": "predeclared controlled fault configuration",
        "comparability_note": (
            "A-D redact oracle outcomes but the harness computes them internally for validity. "
            "Only E exposes recipient classifications and correlated evidence. Do not compare "
            "A-D as detector-accuracy conditions; they measure staged evidence availability."
        ),
    }
    digest = hashlib.sha256(json.dumps(design, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {
        "report_schema_version": 1,
        "experiment_type": "cumulative_A_to_E_synthetic_ablation",
        "input_design_sha256": digest,
        "design": design,
        "record_count": len(records),
        "condition_summaries": summaries,
        "records": records,
        "interpretation_limits": [
            "Synthetic harness results are not findings about unmodified proxy releases.",
            "Identity response differences do not establish cache-key membership.",
            "A-D do not expose oracle classifications and cannot support accuracy metrics.",
            "Only condition E has exported per-recipient oracle and correlated evidence.",
            "Repeated trials in one process/environment are not independent samples by default.",
        ],
    }

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    report = run_cumulative_ablation(repetitions=args.repetitions, timeout=args.timeout)
    rendered = json.dumps(report, indent=2, sort_keys=True) + chr(10)
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
