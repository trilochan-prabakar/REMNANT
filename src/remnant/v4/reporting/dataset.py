"""Load explicitly ground-truth-labeled PRISM-Cache evaluation records."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from remnant.v4.oracle.recipient import OracleClassification
from remnant.v4.reporting.metrics import EvaluationCase, EvaluationMetrics, evaluate_cases


@dataclass(frozen=True, slots=True)
class LabeledEvaluationRecord:
    case_id: str
    scenario_id: str
    ground_truth: str
    classification: OracleClassification
    valid: bool
    evidence_type: str
    provenance: str
    target: str | None = None
    invalid_reason: str | None = None

    def to_evaluation_case(self) -> EvaluationCase:
        return EvaluationCase(
            expected_unsafe=self.ground_truth == "unsafe",
            classification=self.classification,
            valid=self.valid,
        )


def _parse_record(raw: object, *, line_number: int) -> LabeledEvaluationRecord:
    if not isinstance(raw, dict):
        raise ValueError(f"line {line_number}: each record must be a JSON object")
    required = {
        "case_id", "scenario_id", "ground_truth", "classification",
        "valid", "evidence_type", "provenance",
    }
    missing = required - raw.keys()
    if missing:
        raise ValueError(f"line {line_number}: missing fields: {', '.join(sorted(missing))}")
    for field in ("case_id", "scenario_id", "ground_truth", "classification", "evidence_type", "provenance"):
        if not isinstance(raw[field], str) or not raw[field].strip():
            raise ValueError(f"line {line_number}: {field} must be a non-empty string")
    if raw["ground_truth"] not in {"unsafe", "safe"}:
        raise ValueError(f"line {line_number}: ground_truth must be 'unsafe' or 'safe'")
    try:
        classification = OracleClassification(raw["classification"])
    except ValueError as exc:
        raise ValueError(f"line {line_number}: unsupported classification") from exc
    if type(raw["valid"]) is not bool:
        raise ValueError(f"line {line_number}: valid must be a boolean")
    target = raw.get("target")
    if target is not None and (not isinstance(target, str) or not target.strip()):
        raise ValueError(f"line {line_number}: target must be a non-empty string when supplied")
    invalid_reason = raw.get("invalid_reason")
    if not raw["valid"]:
        if not isinstance(invalid_reason, str) or not invalid_reason.strip():
            raise ValueError(f"line {line_number}: invalid records require invalid_reason")
    elif invalid_reason is not None:
        raise ValueError(f"line {line_number}: valid records must not have invalid_reason")
    return LabeledEvaluationRecord(
        case_id=raw["case_id"],
        scenario_id=raw["scenario_id"],
        ground_truth=raw["ground_truth"],
        classification=classification,
        valid=raw["valid"],
        evidence_type=raw["evidence_type"],
        provenance=raw["provenance"],
        target=target,
        invalid_reason=invalid_reason,
    )


def load_evaluation_dataset(path: str | Path) -> tuple[LabeledEvaluationRecord, ...]:
    """Load JSONL records; reject duplicate IDs and malformed or unlabeled rows."""
    records: list[LabeledEvaluationRecord] = []
    seen: set[str] = set()
    with Path(path).open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {line_number}: invalid JSON") from exc
            record = _parse_record(raw, line_number=line_number)
            if record.case_id in seen:
                raise ValueError(f"line {line_number}: duplicate case_id {record.case_id!r}")
            seen.add(record.case_id)
            records.append(record)
    if not records:
        raise ValueError("evaluation dataset contains no records")
    return tuple(records)


def evaluate_records(records: Iterable[LabeledEvaluationRecord]) -> EvaluationMetrics:
    """Evaluate labeled records using the shared inconclusive/invalid-safe metrics."""
    materialized = tuple(records)
    if any(not isinstance(record, LabeledEvaluationRecord) for record in materialized):
        raise TypeError("records must contain LabeledEvaluationRecord values")
    return evaluate_cases(record.to_evaluation_case() for record in materialized)
