#!/usr/bin/env python3
"""Parse REMNANT's bounded, tab-separated ATS cache evidence log."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

FIELDS = (
    "cqtq", "ccid", "ctid", "cqhm", "chi", "ckh",
    "cccs", "chm", "crra", "cwra", "pssc", "sssc",
)
INTEGER_FIELDS = {"ccid", "ctid", "cccs", "crra", "cwra", "pssc", "sssc"}


def parse_log(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, delimiter="\\t")
        for line_number, values in enumerate(reader, start=1):
            if not values or values == list(FIELDS):
                continue
            if len(values) != len(FIELDS):
                raise ValueError(
                    f"line {line_number}: expected {len(FIELDS)} fields, got {len(values)}"
                )
            row: dict[str, Any] = dict(zip(FIELDS, values, strict=True))
            for field in INTEGER_FIELDS:
                value = row[field]
                if value in ("", "-"):
                    row[field] = None
                else:
                    try:
                        row[field] = int(value)
                    except ValueError as exc:
                        raise ValueError(
                            f"line {line_number}: {field} is not an integer: {value!r}"
                        ) from exc
            rows.append(row)
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    cccs_values = [row["cccs"] for row in rows if row["cccs"] is not None]
    return {
        "schema_version": 1,
        "record_count": len(rows),
        "cccs_counts": {
            str(value): cccs_values.count(value) for value in sorted(set(cccs_values))
        },
        "chm_counts": {
            value: sum(row["chm"] == value for row in rows)
            for value in sorted({row["chm"] for row in rows})
        },
        "records": rows,
        "interpretation": {
            "cccs_1": "ATS reports that a collapse attempt eventually obtained a cache hit on a subsequent read attempt; not direct follower-registration proof.",
            "chm_HIT_RWW": "ATS reports a read-while-writer cache hit; not proof of application authorization or representation correctness.",
            "crra_cwra": "Per-transaction cache read/write retry counts.",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    rows = parse_log(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(summarize(rows), indent=2, sort_keys=True) + "\\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
