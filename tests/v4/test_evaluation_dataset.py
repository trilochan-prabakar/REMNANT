"""Tests for labeled dataset loading and metric integration."""
import json

import pytest

from remnant.v4.oracle.recipient import OracleClassification
from remnant.v4.reporting.dataset import evaluate_records, load_evaluation_dataset


FIXTURE = "tests/fixtures/v4/reference-evaluation.jsonl"


def test_reference_dataset_uses_explicit_ground_truth_and_test_provenance():
    records = load_evaluation_dataset(FIXTURE)
    assert len(records) == 2
    assert records[0].ground_truth == "unsafe"
    assert records[0].classification is OracleClassification.UNSAFE
    assert records[0].evidence_type == "synthetic_fault_injection"
    assert records[1].ground_truth == "safe"
    assert records[1].classification is OracleClassification.SAFE
    assert records[1].evidence_type == "synthetic_negative_control"

    metrics = evaluate_records(records)
    assert (metrics.true_positive, metrics.true_negative) == (1, 1)
    assert (metrics.false_positive, metrics.false_negative) == (0, 0)
    assert metrics.precision == 1.0
    assert metrics.recall == 1.0
    assert metrics.f1 == 1.0
    assert metrics.overall_decisive_coverage == 1.0


def test_invalid_dataset_rows_require_reason(tmp_path):
    path = tmp_path / "invalid.jsonl"
    path.write_text(json.dumps({
        "case_id": "invalid-1",
        "scenario_id": "scenario",
        "ground_truth": "safe",
        "classification": "inconclusive",
        "valid": False,
        "evidence_type": "synthetic_negative_control",
        "provenance": "test",
    }) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid records require invalid_reason"):
        load_evaluation_dataset(path)


def test_dataset_rejects_duplicate_case_ids(tmp_path):
    row = {
        "case_id": "duplicate",
        "scenario_id": "scenario",
        "ground_truth": "safe",
        "classification": "safe",
        "valid": True,
        "evidence_type": "synthetic_negative_control",
        "provenance": "test",
    }
    path = tmp_path / "duplicate.jsonl"
    path.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate case_id"):
        load_evaluation_dataset(path)


def test_dataset_rejects_missing_ground_truth(tmp_path):
    path = tmp_path / "missing.jsonl"
    path.write_text(json.dumps({
        "case_id": "missing-label",
        "scenario_id": "scenario",
        "classification": "safe",
        "valid": True,
        "evidence_type": "synthetic_negative_control",
        "provenance": "test",
    }) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing fields"):
        load_evaluation_dataset(path)


def test_report_stratifies_evidence_types_and_targets():
    from scripts.v4.evaluate_dataset import build_evaluation_report

    records = load_evaluation_dataset(FIXTURE)
    report = build_evaluation_report(records)

    assert report["record_count"] == 2
    assert report["overall"]["metrics"]["true_positive"] == 1
    assert report["overall"]["metrics"]["true_negative"] == 1
    assert set(report["by_evidence_type"]) == {
        "synthetic_fault_injection",
        "synthetic_negative_control",
    }
    assert set(report["by_target"]) == {"synthetic-coalescer"}
    assert report["by_evidence_type"]["synthetic_fault_injection"]["metrics"]["recall"] == 1.0
