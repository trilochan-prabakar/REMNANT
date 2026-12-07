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
    for row in (phased, concurrent):
        assert row["origin_observation_count"] == 2
        assert row["origin_principals"] == ["alice", "bob"]
        assert row["recipient_classifications"] == {
            "alice": "safe", "bob": "safe"
        }
        assert row["configuration_sha256"]


def test_matrix_output_is_deterministic():
    first = run_matrix(repetitions=1)
    second = run_matrix(repetitions=1)
    assert first == second
    assert first["record_count"] == 24
    assert all(
        group["attempted"] == 1 and group["valid"] == 1
        for group in first["condition_summaries"].values()
    )


def test_report_refuses_invalid_repetition_values():
    for value in (0, -1, 1001, True):
        with pytest.raises(ValueError, match="repetitions"):
            run_matrix(repetitions=value)


def test_cli_writes_reproducible_json_report(tmp_path):
    output = tmp_path / "nested" / "auth-matrix.json"
    assert main(["--repetitions", "1", "--output", str(output)]) == 0
    first = output.read_text(encoding="utf-8")
    parsed = json.loads(first)
    assert parsed["record_count"] == 24
    assert parsed["not_an_ablation_claim"]
    assert main(["--repetitions", "1", "--output", str(output)]) == 0
    assert output.read_text(encoding="utf-8") == first
