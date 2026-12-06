"""Reproducible controlled synthetic scenario matrix for PRISM-Cache V4.

This runner deliberately does not label the proposed cumulative A-E design an
implemented ablation. It executes only factors that the current synthetic
runner can actually vary: coalescing key mode and authentication-state
transitions. Scheduling remains the runner's deterministic, key-mode-specific
behavior; identity discovery and the recipient oracle remain separate/fixed
capabilities.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Sequence

from remnant.v4.authentication.state import AuthenticationResultState, CredentialState
from remnant.v4.core.config import V4ConfigLoader
from remnant.v4.core.runner import SyntheticExperimentRunner


SCENARIOS = (
    {
        "scenario_id": "resource_only_authorized_cross_principal",
        "factor": "coalescing_key_mode",
        "key_mode": "resource_only",
        "credential_transition": None,
        "result_transition": None,
        "ground_truth": "unsafe",
        "evidence_type": "synthetic_fault_injection",
        "description": "Shared resource-only flight replays the leader representation to another authorized principal.",
    },
    {
        "scenario_id": "principal_resource_authorized_control",
        "factor": "coalescing_key_mode",
        "key_mode": "principal_resource",
        "credential_transition": None,
        "result_transition": None,
        "ground_truth": "safe",
        "evidence_type": "synthetic_negative_control",
        "description": "Principal/resource partitioning keeps authorized principal representations independent.",
    },
    {
        "scenario_id": "resource_only_revoked_recipient",
        "factor": "authentication_state",
        "key_mode": "resource_only",
        "credential_transition": "revoked",
        "result_transition": None,
        "ground_truth": "unsafe",
        "evidence_type": "synthetic_fault_injection",
        "description": "A revoked follower joins a resource-only flight and receives the authorized leader representation.",
    },
    {
        "scenario_id": "principal_resource_revoked_recipient",
        "factor": "authentication_state",
        "key_mode": "principal_resource",
        "credential_transition": "revoked",
        "result_transition": None,
        "ground_truth": "safe",
        "evidence_type": "synthetic_negative_control",
        "description": "A revoked recipient is independently authorized at origin and denied before representation release.",
    },
    {
        "scenario_id": "principal_resource_failed_authentication",
        "factor": "authentication_state",
        "key_mode": "principal_resource",
        "credential_transition": None,
        "result_transition": "failed",
        "ground_truth": "safe",
        "evidence_type": "synthetic_negative_control",
        "description": "A failed authentication result is denied in a principal-partitioned request.",
    },
    {
        "scenario_id": "principal_resource_delayed_authentication",
        "factor": "authentication_state",
        "key_mode": "principal_resource",
        "credential_transition": None,
        "result_transition": "delayed",
        "ground_truth": "safe",
        "evidence_type": "synthetic_negative_control",
        "description": "A pending authentication result remains inconclusive rather than being treated as safe.",
    },
)


def _config(scenario: dict, repetition: int, timeout: float) -> str:
    experiment_id = f"ablation-{scenario['scenario_id']}-{repetition:04d}"
    return f"""schema_version: 1
experiment:
  id: {experiment_id}
  name: PRISM-Cache controlled factor comparison
resource:
  id: report
coalescing:
  key_mode: {scenario['key_mode']}
schedule:
  timeout_seconds: {timeout}
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report]
  - label: bob
    credential_state: valid
    result_state: cached
    resources: [report]
"""


def run_matrix(*, repetitions: int = 1, timeout: float = 2.0) -> dict:
    """Execute the deterministic synthetic scenario matrix.

    Ground truth is fixed by each controlled scenario definition before the
    oracle result is observed. No proxy observations or discovery probes enter.
    """
    if type(repetitions) is not int or repetitions < 1 or repetitions > 1000:
        raise ValueError("repetitions must be an integer between 1 and 1000")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValueError("timeout must be a positive number")

    records = []
    for scenario in SCENARIOS:
        for repetition in range(1, repetitions + 1):
            config = V4ConfigLoader().loads(_config(scenario, repetition, float(timeout)))
            credential_transitions = {}
            result_transitions = {}
            if scenario["credential_transition"]:
                credential_transitions["bob"] = CredentialState(scenario["credential_transition"])
            if scenario["result_transition"]:
                result_transitions["bob"] = AuthenticationResultState(scenario["result_transition"])

            result = asyncio.run(
                SyntheticExperimentRunner(config).run(
                    credential_transitions=credential_transitions,
                    result_transitions=result_transitions,
                )
            )
            decisions = {item.principal_label: item for item in result.decisions}
            bob = decisions["bob"]
            events = result.journal.snapshot()
            records.append({
                "case_id": f"{scenario['scenario_id']}-{repetition:04d}",
                "scenario_id": scenario["scenario_id"],
                "factor": scenario["factor"],
                "factor_level": scenario["key_mode"] if scenario["factor"] == "coalescing_key_mode" else (
                    scenario["credential_transition"] or scenario["result_transition"]
                ),
                "ground_truth": scenario["ground_truth"],
                "classification": bob.classification.value,
                "valid": result.valid,
                "invalid_reason": ";".join(result.invalid_reasons) if result.invalid_reasons else None,
                "evidence_type": scenario["evidence_type"],
                "provenance": "scripts/v4/run_ablation_matrix.py:" + scenario["scenario_id"],
                "target": "synthetic-coalescer",
                "repetition": repetition,
                "response_statuses": dict(result.response_statuses),
                "recipient_classifications": {
                    label: decision.classification.value
                    for label, decision in sorted(decisions.items())
                },
                "foreign_canary_match": bob.foreign_canary_match,
                "foreign_header_match": bob.foreign_header_match,
                "origin_observation_count": len(result.origin_observations),
                "origin_principals": sorted(
                    observation.principal_label for observation in result.origin_observations
                ),
                "event_count": len(events),
                "event_types": dict(sorted(Counter(e.event_type.value for e in events).items())),
                "origin_request_ids_sha256": hashlib.sha256(
                    "|".join(sorted(o.request_id for o in result.origin_observations)).encode("utf-8")
                ).hexdigest(),
                "configuration_sha256": config.sha256,
                "schedule_semantics": (
                    "leader_then_followers_deterministic"
                    if scenario["key_mode"] == "resource_only"
                    else "principal_cohort_barrier_deterministic"
                ),
            })

    summary = {}
    for factor in ("coalescing_key_mode", "authentication_state"):
        rows = [r for r in records if r["factor"] == factor]
        grouped = {}
        for scenario_id in sorted({r["scenario_id"] for r in rows}):
            group = [r for r in rows if r["scenario_id"] == scenario_id]
            grouped[scenario_id] = {
                "attempted": len(group),
                "valid": sum(r["valid"] for r in group),
                "ground_truth": group[0]["ground_truth"],
                "classifications": dict(sorted(Counter(r["classification"] for r in group if r["valid"]).items())),
                "invalid_reason_counts": dict(sorted(Counter(r["invalid_reason"] for r in group if not r["valid"]).items())),
                "evidence_type": group[0]["evidence_type"],
            }
        summary[factor] = grouped

    canonical_input = json.dumps(
        {"repetitions": repetitions, "timeout": float(timeout), "scenarios": SCENARIOS},
        sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")
    return {
        "report_schema_version": 1,
        "experiment_type": "controlled_synthetic_scenario_matrix",
        "design_scope": "descriptive_scenario_matrix_not_a_full_factorial_or_causal_ablation",
        "not_an_ablation_claim": (
            "This is not the proposed cumulative A-E ablation. Identity discovery "
            "is a separate probe; deterministic scheduling is coupled to key mode; "
            "the recipient oracle is fixed and always enabled."
        ),
        "input_design_sha256": hashlib.sha256(canonical_input).hexdigest(),
        "repetitions_per_scenario": repetitions,
        "scenario_count": len(SCENARIOS),
        "record_count": len(records),
        "factor_summaries": summary,
        "records": records,
        "evidence_strata": {
            kind: sum(r["evidence_type"] == kind for r in records)
            for kind in sorted({r["evidence_type"] for r in records})
        },
        "interpretation_limits": [
            "Synthetic fault injection and synthetic negative controls are separate evidence strata.",
            "No unmodified real-proxy observation or upstream advisory reproduction is included.",
            "Ground truth is declared by the controlled scenario design, not inferred from oracle output.",
            "INCONCLUSIVE remains a distinct classification and is never converted to SAFE.",
            "The deterministic runner is not a performance measurement; tiny default runs are wiring checks only.",
            "Event counts and origin-request counts are diagnostic evidence, not standalone security findings.",
            "This is a descriptive scenario matrix, not a fully crossed factorial design or causal ablation.",
            "Scheduling remains coupled to key mode; identity discovery is not a runner toggle; the recipient oracle remains enabled in every case.",
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--output", help="Write deterministic JSON report to this path (stdout otherwise)")
    args = parser.parse_args(argv)
    report = run_matrix(repetitions=args.repetitions, timeout=args.timeout)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
