"""Tests for the cumulative A–E synthetic ablation runner."""
from scripts.v4.run_cumulative_ablation import run_cumulative_ablation


def test_cumulative_design_has_five_staged_conditions_and_repetitions():
    report = run_cumulative_ablation(repetitions=1)
    assert report["experiment_type"] == "cumulative_A_to_E_synthetic_ablation"
    assert report["record_count"] == 5
    assert report["design"]["total_trials"] == 5
    assert [item["id"] for item in report["design"]["conditions"]] == [
        "A", "B", "C", "D", "E"
    ]
    assert all(row["valid"] for row in report["records"])


def test_capabilities_are_cumulative_and_oracle_is_exported_only_in_E():
    report = run_cumulative_ablation(repetitions=1)
    rows = {row["condition"]: row for row in report["records"]}
    assert not rows["A"]["identity_discovery_enabled"]
    assert rows["B"]["identity_discovery_enabled"]
    assert not rows["B"]["phase_scheduling_enabled"]
    assert rows["C"]["phase_scheduling_enabled"]
    assert rows["D"]["auth_transitions_enabled"]
    assert rows["E"]["full_oracle_evidence_enabled"]
    for condition in ("A", "B", "C", "D"):
        assert rows[condition]["classification"] is None
        assert rows[condition]["oracle_evidence_status"].endswith("redacted_until_condition_E")
    assert rows["E"]["classification"] in {"safe", "unsafe", "inconclusive"}
    assert set(rows["E"]["recipient_decisions"]) == {"alice", "bob"}
    assert rows["E"]["correlated_evidence"]["origin_request_ids"]


def test_identity_discovery_is_fingerprint_only_and_reported_from_B_onward():
    report = run_cumulative_ablation(repetitions=1)
    rows = {row["condition"]: row for row in report["records"]}
    assert rows["A"]["identity_discovery_evidence"] is None
    for condition in ("B", "C", "D", "E"):
        evidence = rows[condition]["identity_discovery_evidence"]
        assert evidence["probe_count"] == 2
        assert evidence["response_changed"] is True
        assert evidence["interpretation"].endswith("cache-key membership not tested")


def test_invalid_repetition_values_are_rejected():
    import pytest
    for value in (0, -1, 1001, True):
        with pytest.raises(ValueError, match="repetitions"):
            run_cumulative_ablation(repetitions=value)
def test_cli_writes_valid_json_with_repetition_metrics(tmp_path):
    import json
    from scripts.v4.run_cumulative_ablation import main

    output = tmp_path / "reports" / "cumulative.json"
    assert main(["--repetitions", "1", "--output", str(output)]) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["record_count"] == 5
    assert report["condition_summaries"]["A"]["validity_rate_wilson_95"]
    assert report["condition_summaries"]["E"]["oracle_metrics"]["recall"] is not None
    assert report["condition_summaries"]["A"].get("oracle_metrics") is None
