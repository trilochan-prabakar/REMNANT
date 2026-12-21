#!/usr/bin/env python3
"""Summarize Phase 11's fixed-attempt Varnish T2 follower-isolation campaign."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

CELLS = {
    "none": "E10-T2-follower-matrix-none-8k",
    "same_only": "E10-T2-follower-matrix-same-only-8k",
    "cross_only": "E10-T2-follower-matrix-cross-only-8k",
    "both": "E10-T2-follower-matrix-both-8k",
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
    cells = {}
    for cell, scenario in CELLS.items():
        record = {
            "scenario": scenario,
            "scheduled_attempts": attempts,
            "attempt_records": 0,
            "analysis_reports": 0,
            "runner_nonzero": 0,
            "valid_trials": 0,
            "invalid_trials": 0,
            "recipient_rows": 0,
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
                continue
            report = json.loads(report_path.read_text(encoding="utf-8"))
            record["analysis_reports"] += 1
            summary = report.get("summary", {})
            validity = summary.get("trial_validity", {})
            record["valid_trials"] += int(validity.get("valid", 0))
            record["invalid_trials"] += sum(
                int(value) for key, value in validity.items() if key != "valid"
            )
            record["recipient_rows"] += int(summary.get("recipient_results", 0))
            for key, value in summary.get("outcomes", {}).items():
                if key in record["outcomes"]:
                    record["outcomes"][key] += int(value)
        cells[cell] = record
    return {"expected_attempts_per_cell": attempts, "cells": cells}


def render_markdown(data: dict) -> str:
    lines = [
        "# Phase 11 Varnish T2 confirmatory campaign summary",
        "",
        f"Expected scheduled attempts per cell: **{data['expected_attempts_per_cell']}**.",
        "A missing analysis report is retained as an incomplete attempt, not a correctness failure.",
        "",
        "| Cell | Attempt records | Analysis reports | Runner nonzero | Valid trials | Invalid trials | Recipient rows |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for cell, record in data["cells"].items():
        lines.append(
            f"| {cell} | {record['attempt_records']} | {record['analysis_reports']} | "
            f"{record['runner_nonzero']} | {record['valid_trials']} | "
            f"{record['invalid_trials']} | {record['recipient_rows']} |"
        )
    lines.extend(["", "## Recipient outcome totals", ""])
    for cell, record in data["cells"].items():
        nonzero = {k: v for k, v in record["outcomes"].items() if v}
        lines.append(f"- **{cell}:** " + (", ".join(f"{k}={v}" for k, v in nonzero.items()) or "no classified rows"))
    lines.extend([
        "",
        "## Interpretation guardrails",
        "",
        "- Trial validity and recipient correctness are separate dimensions.",
        "- Do not treat recipient rows within a cohort as independent trials.",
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
