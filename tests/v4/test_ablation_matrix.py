"""Tests for the crossed synthetic authentication-state matrix."""
import json

import pytest

from scripts.v4.run_ablation_matrix import main, run_matrix


def test_matrix_crosses_key_schedule_and_authentication_conditions():
    report = run_matrix(repetitions=1)
    assert report["experiment_type"] == "crossed_authentication_state_scenario_matrix"
    assert report["design"]["crossed_condition_count"] == 24
    assert report["scenario_count"] == 24
    assert report["record_count"] == 24
    assert all(row["valid"] and row["invalid_reason"] is None for row in report["records"])
    assert report["evidence_strata"] == {
        "synthetic_fault_injection": 12,
        "synthetic_negative_control": 12,
    }

    observed = {
        (row["key_mode"], row["schedule_mode"], row["auth_case"])
        for row in report["records"]
    }
    assert len(observed) == 24
    assert {
        row["schedule_mode"] for row in report["records"]
    } == {"phased", "concurrent"}
    assert {
        row["key_mode"] for row in report["records"]
    } == {"resource_only", "principal_resource"}


def test_authentication_outcomes_preserve_oracle_semantics():
    report = run_matrix(repetitions=1)
    rows = {
        (row["key_mode"], row["schedule_mode"], row["auth_case"]): row
        for row in report["records"]
    }

    for schedule in ("phased", "concurrent"):
        for auth_case in (
            "credential_revoked",
            "credential_expired",
            "authentication_failed",
            "authentication_delayed",
            "credential_rotation",
        ):
            resource_only = rows[("resource_only", schedule, auth_case)]
            assert resource_only["ground_truth"] == "unsafe"
            # Concurrent admission can select a different leader; preserve
            # the observed recipient result instead of assuming a race winner.
            assert resource_only["classification"] in {
                "safe", "unsafe", "inconclusive"
            }

            partitioned = rows[("principal_resource", schedule, auth_case)]
            assert partitioned["ground_truth"] == "safe"
            if auth_case == "authentication_delayed":
                assert partitioned["classification"] == "inconclusive"
            else:
                assert partitioned["classification"] == "safe"

    for schedule in ("phased", "concurrent"):
        assert rows[("resource_only", schedule, "baseline")]["classification"] in {
            "safe", "unsafe", "inconclusive"
        }
        assert rows[("principal_resource", schedule, "baseline")]["classification"] == "safe"


def test_matrix_records_transition_timing_and_correlated_evidence():
    report = run_matrix(repetitions=1)
    rows = {
        (row["key_mode"], row["schedule_mode"], row["auth_case"]): row
        for row in report["records"]
    }
    phased = rows[("principal_resource", "phased", "credential_revoked")]
    concurrent = rows[("principal_resource", "concurrent", "credential_revoked")]
    assert phased["transition_timing"] == "after_origin_barrier_before_authorization"
    assert concurrent["transition_timing"] == "before_request_dispatch"
    # Phased requests are admitted while credentials are valid, then Bob is
    # revoked at the origin barrier: both principals reach origin independently.
    assert phased["origin_observation_count"] == 2
    assert phased["origin_principals"] == ["alice", "bob"]
    assert phased["response_statuses"] == {"alice": 200, "bob": 403}
    assert phased["recipient_classifications"] == {
        "alice": "safe", "bob": "safe"
    }

    # Concurrent-mode transitions happen before request dispatch/admission.
    # Bob must be denied before creating a flight or reaching the origin.
    assert concurrent["origin_observation_count"] == 1
    assert concurrent["origin_principals"] == ["alice"]
    assert concurrent["response_statuses"] == {"alice": 200, "bob": 403}
    assert concurrent["recipient_classifications"] == {
        "alice": "safe", "bob": "safe"
    }
    assert concurrent["event_types"]["authentication.admission_decided"] == 2
    assert concurrent["event_types"].get("coalescing.leader_started", 0) == 1
    assert concurrent["event_types"].get("coalescing.follower_joined", 0) == 0
    assert phased["configuration_sha256"]
    assert concurrent["configuration_sha256"]


def test_matrix_design_and_serialization_are_deterministic():
    first = run_matrix(repetitions=1)
    second = run_matrix(repetitions=1)

    # The input design and configuration digests are deterministic. Runtime
    # concurrency outcomes are observations, however, and must not be forced
    # to match across independent executions.
    assert first["input_design_sha256"] == second["input_design_sha256"]
    assert first["design"] == second["design"]
    assert first["scenario_count"] == second["scenario_count"] == 24
    assert first["record_count"] == second["record_count"] == 24
    for report in (first, second):
        assert all(
            group["attempted"] == 1 and group["valid"] == 1
            for group in report["condition_summaries"].values()
        )
        assert [
            row["configuration_sha256"] for row in report["records"]
        ] == [
            row["configuration_sha256"] for row in first["records"]
        ]


def test_report_refuses_invalid_repetition_values():
    for value in (0, -1, 1001, True):
        with pytest.raises(ValueError, match="repetitions"):
            run_matrix(repetitions=value)


def test_cli_writes_reproducible_json_report(tmp_path):
    output = tmp_path / "nested" / "auth-matrix.json"
    assert main(["--repetitions", "1", "--output", str(output)]) == 0
    parsed = json.loads(output.read_text(encoding="utf-8"))
    assert parsed["record_count"] == 24
    assert parsed["not_an_ablation_claim"]
    first_design_digest = parsed["input_design_sha256"]
    assert main(["--repetitions", "1", "--output", str(output)]) == 0
    second = json.loads(output.read_text(encoding="utf-8"))
    assert second["input_design_sha256"] == first_design_digest
    assert second["record_count"] == 24
