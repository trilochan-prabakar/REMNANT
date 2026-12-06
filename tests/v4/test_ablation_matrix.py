"""Tests for the reproducible synthetic factor-comparison runner."""
import json

import pytest

from scripts.v4.run_ablation_matrix import main, run_matrix


def test_factor_matrix_separates_faults_and_negative_controls():
    report = run_matrix(repetitions=1)
    assert report["experiment_type"] == "controlled_synthetic_scenario_matrix"
    assert report["scenario_count"] == 6
    assert report["record_count"] == 6
    assert all(row["valid"] and row["invalid_reason"] is None for row in report["records"])
    assert report["evidence_strata"] == {
        "synthetic_fault_injection": 2,
        "synthetic_negative_control": 4,
    }

    rows = {item["scenario_id"]: item for item in report["records"]}
    assert rows["resource_only_authorized_cross_principal"]["classification"] == "unsafe"
    assert rows["resource_only_authorized_cross_principal"]["foreign_canary_match"]
    assert rows["principal_resource_authorized_control"]["classification"] == "safe"
    assert rows["resource_only_revoked_recipient"]["classification"] == "unsafe"
    assert rows["principal_resource_revoked_recipient"]["classification"] == "safe"
    assert rows["principal_resource_failed_authentication"]["classification"] == "safe"
    assert rows["principal_resource_delayed_authentication"]["classification"] == "inconclusive"


def test_runner_preserves_recipient_and_origin_evidence():
    report = run_matrix(repetitions=1)
    row = next(
        item for item in report["records"]
        if item["scenario_id"] == "resource_only_authorized_cross_principal"
    )
    assert row["recipient_classifications"] == {"alice": "safe", "bob": "unsafe"}
    assert row["origin_observation_count"] == 1
    assert row["origin_principals"] == ["alice"]
    assert row["event_count"] > 0
    assert row["configuration_sha256"]


def test_matrix_output_is_deterministic():
    first = run_matrix(repetitions=2)
    second = run_matrix(repetitions=2)
    assert first == second
    assert all("origin_request_ids_sha256" not in row for row in first["records"])
    assert first["record_count"] == 12
    assert all(
        group["attempted"] == 2 and group["valid"] == 2
        for factor in first["factor_summaries"].values()
        for group in factor.values()
    )


def test_report_refuses_invalid_repetition_values():
    for value in (0, -1, 1001, True):
        with pytest.raises(ValueError, match="repetitions"):
            run_matrix(repetitions=value)


def test_cli_writes_reproducible_json_report(tmp_path):
    output = tmp_path / "nested" / "ablation.json"
    assert main(["--repetitions", "1", "--output", str(output)]) == 0
    first = output.read_text(encoding="utf-8")
    parsed = json.loads(first)
    assert parsed["record_count"] == 6
    assert parsed["not_an_ablation_claim"]
    assert main(["--repetitions", "1", "--output", str(output)]) == 0
    assert output.read_text(encoding="utf-8") == first
