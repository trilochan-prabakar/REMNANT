"""Aggregate labeled PRISM-Cache JSONL datasets into reproducible JSON reports."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Sequence

from remnant.v4.reporting.dataset import (
    LabeledEvaluationRecord,
    evaluate_records,
    load_evaluation_dataset,
)
from remnant.v4.reporting.repetition import summarize_repetitions


def _group_records(records: tuple[LabeledEvaluationRecord, ...], field: str) -> dict[str, list[LabeledEvaluationRecord]]:
    groups: dict[str, list[LabeledEvaluationRecord]] = defaultdict(list)
    for record in records:
        value = getattr(record, field)
        groups[str(value) if value is not None else "unspecified"].append(record)
    return dict(sorted(groups.items()))


def _summarize(records: tuple[LabeledEvaluationRecord, ...]) -> dict:
    metrics = asdict(evaluate_records(records))
    invalid_reasons = Counter(
        record.invalid_reason for record in records if not record.valid
    )
    return {
        "record_count": len(records),
        "ground_truth_counts": dict(sorted(Counter(r.ground_truth for r in records).items())),
        "classification_counts": dict(sorted(Counter(r.classification.value for r in records).items())),
        "invalid_reason_counts": dict(sorted(invalid_reasons.items())),
        "metrics": metrics,
    }


def build_evaluation_report(records: tuple[LabeledEvaluationRecord, ...]) -> dict:
    """Build overall, evidence/target strata, and repeated-run stability summaries."""
    if not records:
        raise ValueError("cannot report an empty evaluation dataset")
    return {
        "report_schema_version": 2,
        "record_count": len(records),
        "overall": _summarize(records),
        "by_evidence_type": {
            key: _summarize(group)
            for key, group in _group_records(records, "evidence_type").items()
        },
        "by_target": {
            key: _summarize(group)
            for key, group in _group_records(records, "target").items()
        },
        "repetition_stability": [
            asdict(item) for item in summarize_repetitions(records)
        ],
        "interpretation_note": (
            "Ground truth is supplied by the dataset, never inferred from oracle output. "
            "Inconclusive and invalid cases remain separately accounted. Stratified results "
            "must be used when evidence types or targets differ. Wilson intervals are "
            "reported for binomial proportions; F1 is a point estimate."
        ),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Ground-truth-labeled JSONL dataset")
    parser.add_argument("--output", help="Write JSON report to this path instead of stdout")
    args = parser.parse_args(argv)

    records = load_evaluation_dataset(args.input)
    report = build_evaluation_report(records)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
