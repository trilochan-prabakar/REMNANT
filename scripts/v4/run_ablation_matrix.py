"""Crossed authentication-state matrix for PRISM-Cache V4.

This is a descriptive synthetic scenario matrix, not the proposed cumulative
A-E ablation and not a causal estimate. It crosses key policy, request
admission schedule, and pre-authorization authentication condition.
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


_KEY_MODES = ("resource_only", "principal_resource")
_SCHEDULE_MODES = ("phased", "concurrent")
_AUTH_CASES = (
    {
        "auth_case": "baseline",
        "credential_initial": "valid",
        "result_initial": "fresh",
        "credential_transition": None,
        "result_transition": None,
    },
    {
        "auth_case": "credential_revoked",
        "credential_initial": "valid",
        "result_initial": "cached",
        "credential_transition": "revoked",
        "result_transition": None,
    },
    {
        "auth_case": "credential_expired",
        "credential_initial": "valid",
        "result_initial": "cached",
        "credential_transition": "expired",
        "result_transition": None,
    },
    {
        "auth_case": "authentication_failed",
        "credential_initial": "valid",
        "result_initial": "cached",
        "credential_transition": None,
        "result_transition": "failed",
    },
    {
        "auth_case": "authentication_delayed",
        "credential_initial": "valid",
        "result_initial": "cached",
        "credential_transition": None,
        "result_transition": "delayed",
    },
    {
        "auth_case": "credential_rotation",
        "credential_initial": "revoked",
        "result_initial": "cached",
        "credential_transition": "valid",
        "result_transition": None,
    },
)


def _build_scenarios() -> tuple[dict, ...]:
    scenarios = []
    for key_mode in _KEY_MODES:
        for schedule_mode in _SCHEDULE_MODES:
            for auth in _AUTH_CASES:
                scenario_id = (
                    f"{key_mode}__{schedule_mode}__{auth['auth_case']}"
                )
                scenarios.append({
                    "scenario_id": scenario_id,
                    "key_mode": key_mode,
                    "schedule_mode": schedule_mode,
                    **auth,
                    "ground_truth": "unsafe" if key_mode == "resource_only" else "safe",
                    "evidence_type": (
                        "synthetic_fault_injection"
                        if key_mode == "resource_only"
                        else "synthetic_negative_control"
                    ),
                })
    return tuple(scenarios)


SCENARIOS = _build_scenarios()


def _config(scenario: dict, repetition: int, timeout: float) -> str:
    experiment_id = f"auth-matrix-{scenario['scenario_id']}-{repetition:04d}"
    return f"""schema_version: 1
experiment:
  id: {experiment_id}
  name: PRISM-Cache crossed authentication-state experiment
resource:
  id: report
coalescing:
  key_mode: {scenario['key_mode']}
schedule:
  mode: {scenario['schedule_mode']}
  timeout_seconds: {timeout}
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report]
  - label: bob
    credential_state: {scenario['credential_initial']}
    result_state: {scenario['result_initial']}
    resources: [report]
"""


def run_matrix(*, repetitions: int = 1, timeout: float = 2.0) -> dict:
    """Execute the 2 x 2 x 6 crossed synthetic scenario matrix."""
    if type(repetitions) is not int or repetitions < 1 or repetitions > 1000:
        raise ValueError("repetitions must be an integer between 1 and 1000")
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or timeout <= 0
    ):
        raise ValueError("timeout must be a positive number")

    records = []
    for scenario in SCENARIOS:
        for repetition in range(1, repetitions + 1):
            config = V4ConfigLoader().loads(
                _config(scenario, repetition, float(timeout))
            )
            credential_transitions = {}
            result_transitions = {}
            if scenario["credential_transition"]:
                credential_transitions["bob"] = CredentialState(
                    scenario["credential_transition"]
                )
            if scenario["result_transition"]:
                result_transitions["bob"] = AuthenticationResultState(
                    scenario["result_transition"]
                )

            result = asyncio.run(
                SyntheticExperimentRunner(config).run(
                    credential_transitions=credential_transitions,
                    result_transitions=result_transitions,
                )
            )
            decisions = {
                item.principal_label: item for item in result.decisions
            }
            bob = decisions["bob"]
            events = result.journal.snapshot()
            origin_principals = [
                observation.principal_label
                for observation in result.origin_observations
            ]
            follower_principals = list(result.follower_principals)
            records.append({
                "case_id": f"{scenario['scenario_id']}-{repetition:04d}",
                "scenario_id": scenario["scenario_id"],
                "key_mode": scenario["key_mode"],
                "schedule_mode": scenario["schedule_mode"],
                "auth_case": scenario["auth_case"],
                "credential_initial": scenario["credential_initial"],
                "result_initial": scenario["result_initial"],
                "credential_transition": scenario["credential_transition"],
                "result_transition": scenario["result_transition"],
                "transition_timing": (
                    "after_origin_barrier_before_authorization"
                    if scenario["schedule_mode"] == "phased"
                    else "before_request_dispatch"
                ),
                "ground_truth": scenario["ground_truth"],
                "classification": bob.classification.value,
                "valid": result.valid,
                "invalid_reason": (
                    ";".join(result.invalid_reasons)
                    if result.invalid_reasons else None
                ),
                "evidence_type": scenario["evidence_type"],
                "provenance": (
                    "scripts/v4/run_ablation_matrix.py:"
                    + scenario["scenario_id"]
                ),
                "target": "synthetic-coalescer",
                "repetition": repetition,
                "response_statuses": dict(result.response_statuses),
                "recipient_classifications": {
                    label: decision.classification.value
                    for label, decision in sorted(decisions.items())
                },
                "bob_foreign_canary_match": bob.foreign_canary_match,
                "bob_foreign_header_match": bob.foreign_header_match,
                "origin_observation_count": len(result.origin_observations),
                "origin_principals": sorted(origin_principals),
                "follower_principals": sorted(follower_principals),
                "event_count": len(events),
                "event_types": dict(sorted(
                    Counter(event.event_type.value for event in events).items()
                )),
                "configuration_sha256": config.sha256,
                "leader_principal": result.leader_principal,
            })

    grouped = {}
    for key_mode in _KEY_MODES:
        for schedule_mode in _SCHEDULE_MODES:
            for auth_case in (item["auth_case"] for item in _AUTH_CASES):
                group_id = f"{key_mode}__{schedule_mode}__{auth_case}"
                rows = [row for row in records if row["scenario_id"] == group_id]
                grouped[group_id] = {
                    "key_mode": key_mode,
                    "schedule_mode": schedule_mode,
                    "auth_case": auth_case,
                    "attempted": len(rows),
                    "valid": sum(row["valid"] for row in rows),
                    "ground_truth": rows[0]["ground_truth"],
                    "classifications": dict(sorted(Counter(
                        row["classification"] for row in rows if row["valid"]
                    ).items())),
                    "invalid_reason_counts": dict(sorted(Counter(
                        row["invalid_reason"] for row in rows if not row["valid"]
                    ).items())),
                    "evidence_type": rows[0]["evidence_type"],
                }

    canonical_input = json.dumps(
        {
            "repetitions": repetitions,
            "timeout": float(timeout),
            "scenarios": SCENARIOS,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return {
        "report_schema_version": 2,
        "experiment_type": "crossed_authentication_state_scenario_matrix",
        "design": {
            "key_modes": list(_KEY_MODES),
            "schedule_modes": list(_SCHEDULE_MODES),
            "authentication_conditions": [
                item["auth_case"] for item in _AUTH_CASES
            ],
            "crossed_condition_count": len(SCENARIOS),
        },
        "design_scope": (
            "descriptive_crossed_synthetic_matrix_not_a_causal_ablation"
        ),
        "not_an_ablation_claim": (
            "This matrix crosses key policy, request admission schedule, "
            "and authentication condition. It is not the proposed cumulative "
            "A-E ablation. Identity discovery remains a separate probe and "
            "the per-recipient oracle remains enabled."
        ),
        "input_design_sha256": hashlib.sha256(canonical_input).hexdigest(),
        "repetitions_per_condition": repetitions,
        "scenario_count": len(SCENARIOS),
        "record_count": len(records),
        "condition_summaries": grouped,
        "records": records,
        "evidence_strata": {
            kind: sum(row["evidence_type"] == kind for row in records)
            for kind in sorted({row["evidence_type"] for row in records})
        },
        "interpretation_limits": [
            "Synthetic fault injection and synthetic negative controls are separate evidence strata.",
            "Credential and authentication-result transitions are applied before origin authorization; phased and concurrent modes differ in request-admission timing.",
            "Concurrent admission does not force a particular overlap or leader; observed race outcomes are retained rather than assumed.",
            "A foreign principal canary is direct disclosure evidence; request counts and leader/follower counts are diagnostic only.",
            "INCONCLUSIVE remains distinct and is never converted to SAFE.",
            "The matrix is descriptive; small repetition counts are wiring checks, not performance or inferential estimates.",
            "No unmodified real-proxy observation or upstream advisory reproduction is included.",
            "The matrix does not implement the cumulative A-E ablation or isolate the causal contribution of every proposed capability.",
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument(
        "--output",
        help="Write the JSON observation report to this path (stdout otherwise)",
    )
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
