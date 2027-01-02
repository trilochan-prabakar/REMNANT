#!/usr/bin/env python3
"""Summarize Phase 11 fixed-attempt Varnish T2 evidence without conflating rows and trials."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

CELLS = {
    "none": ("E10-T2-follower-matrix-none-8k", 1),
    "same_only": ("E10-T2-follower-matrix-same-only-8k", 2),
    "cross_only": ("E10-T2-follower-matrix-cross-only-8k", 2),
    "both": ("E10-T2-follower-matrix-both-8k", 3),
}
OUTCOME_KEYS = (
    "correct_reuse",
    "correct_fallback",
    "correct_partition",
    "correct_validation",
    "unauthorized_reuse",
    "representation_mismatch",
    "header_mismatch",
    "incomplete_response",
    "timeout_or_hang",
    "inconclusive",
)


def summarize(root: Path, attempts: int) -> dict:
    cells: dict[str, dict] = {}
    for cell, (scenario, expected_rows) in CELLS.items():
        record = {
            "scenario": scenario,
            "expected_recipient_rows_per_valid_report": expected_rows,
            "scheduled_attempts": attempts,
            "attempt_records": 0,
            "analysis_reports": 0,
            "valid_trial_reports": 0,
            "invalid_trial_reports": 0,
            "incomplete_attempts": 0,
            "runner_nonzero": 0,
            "recipient_rows": 0,
            "valid_recipient_rows": 0,
            "invalid_recipient_rows": 0,
            "outcomes": {key: 0 for key in OUTCOME_KEYS},
        }
        for attempt in range(1, attempts + 1):
            folder = root / f"attempt-{attempt}" / scenario
            schedule_path = folder / "schedule-execution.json"
            report_path = folder / "analysis-report.json"
            if schedule_path.exists():
                schedule = json.loads(schedule_path.read_text(encoding="utf-8"))
                record["attempt_records"] += 1
                if schedule.get("runner_exit_code") != 0:
                    record["runner_nonzero"] += 1
            if not report_path.exists():
                record["incomplete_attempts"] += 1
                continue

            report = json.loads(report_path.read_text(encoding="utf-8"))
            record["analysis_reports"] += 1
            rows = report.get("results", [])
            summary = report.get("summary", {})
            validity = summary.get("trial_validity", {})
            valid_rows = int(validity.get("valid", 0))
            invalid_rows = sum(
                int(value) for key, value in validity.items() if key != "valid"
            )
            record["recipient_rows"] += len(rows)
            record["valid_recipient_rows"] += valid_rows
            record["invalid_recipient_rows"] += invalid_rows

            report_valid = (
                report.get("scenario_id") == scenario.upper().replace("-", "_")
                and len(rows) == expected_rows
                and valid_rows == expected_rows
                and invalid_rows == 0
            )
            if report_valid:
                record["valid_trial_reports"] += 1
            else:
                record["invalid_trial_reports"] += 1

            for row in rows:
                outcome = row.get("outcome", "unclassified")
                if outcome in record["outcomes"]:
                    record["outcomes"][outcome] += 1

        cells[cell] = record
    return {"expected_attempts_per_cell": attempts, "cells": cells}


def render_markdown(data: dict) -> str:
    lines = [
        "# Phase 11 Varnish T2 confirmatory campaign summary",
        "",
        f"Scheduled attempts per cell: **{data['expected_attempts_per_cell']}**.",
        "Trial reports, recipient rows and incomplete attempts are counted separately.",
        "",
        "| Cell | Scheduled | Reports | Valid trial reports | Incomplete | Runner nonzero | Recipient rows |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for cell, record in data["cells"].items():
        lines.append(
            f"| {cell} | {record['scheduled_attempts']} | {record['analysis_reports']} | "
            f"{record['valid_trial_reports']} | {record['incomplete_attempts']} | "
            f"{record['runner_nonzero']} | {record['recipient_rows']} |"
        )
    lines.extend(["", "## Recipient outcome totals", ""])
    for cell, record in data["cells"].items():
        nonzero = {key: value for key, value in record["outcomes"].items() if value}
        lines.append(
            f"- **{cell}:** "
            + (", ".join(f"{key}={value}" for key, value in nonzero.items()) or "no classified rows")
        )
    lines.extend([
        "",
        "## Interpretation guardrails",
        "",
        "- A trial report may contain multiple recipient rows; these are not independent trials.",
        "- A missing analysis report is an incomplete attempt, not a correctness failure.",
        "- Trial validity and recipient correctness are separate dimensions.",
        "- Shared origin IDs and response correlation are not direct proof of Varnish waiter attachment.",
        "- Keep all partial, timed-out and invalid attempts in the evidence archive.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--attempts", type=int, default=30)
    args = parser.parse_args()
    data = summarize(args.root, args.attempts)
    args.root.mkdir(parents=True, exist_ok=True)
    (args.root / "summary.json").write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (args.root / "summary.md").write_text(render_markdown(data), encoding="utf-8")
    missing = [
        cell for cell, record in data["cells"].items()
        if record["attempt_records"] != args.attempts
    ]
    if missing:
        print("missing attempt records for: " + ", ".join(missing))
        return 2
    print(render_markdown(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
