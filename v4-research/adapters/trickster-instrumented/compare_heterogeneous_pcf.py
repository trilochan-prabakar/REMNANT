#!/usr/bin/env python3
"""Compare instrumented and uninstrumented heterogeneous Trickster T2 outcomes."""
from __future__ import annotations
import argparse
import json
from pathlib import Path


def load(path: Path) -> dict:
    report = json.loads((path / "analysis-report.json").read_text(encoding="utf-8"))
    rows = report["results"]
    if len(rows) != 15 or any(r["trial_validity"] != "valid" for r in rows):
        raise SystemExit(f"{path}: expected 15 valid recipient rows")
    keyed = {(r["repetition"], r["recipient_id"]): r for r in rows}
    if len(keyed) != 15:
        raise SystemExit(f"{path}: duplicate repetition/recipient result")
    return {"scenario_id": report["scenario_id"], "rows": keyed}


def compare(instrumented: Path, uninstrumented: Path) -> dict:
    a, b = load(instrumented), load(uninstrumented)
    if a["scenario_id"] != b["scenario_id"]:
        raise SystemExit("scenario IDs differ between instrumentation arms")
    if a["rows"].keys() != b["rows"].keys():
        raise SystemExit("recipient/repetition sets differ between instrumentation arms")
    differences = []
    for key in sorted(a["rows"]):
        left, right = a["rows"][key], b["rows"][key]
        for field in ("outcome", "completion", "status_code", "body_sha256", "body_bytes"):
            if left.get(field) != right.get(field):
                differences.append({"repetition": key[0], "recipient_id": key[1], "field": field,
                                    "instrumented": left.get(field), "uninstrumented": right.get(field)})
    if differences:
        raise SystemExit("instrumentation outcome/body equivalence failed: " + json.dumps(differences[:20]))
    return {"scenario_id": a["scenario_id"], "recipient_rows_compared": len(a["rows"]),
            "equivalent_fields": ["outcome", "completion", "status_code", "body_sha256", "body_bytes"],
            "equivalent": True,
            "interpretation": "Five sequential repetitions per arm; equivalence is descriptive and does not establish zero instrumentation overhead."}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--instrumented", required=True, type=Path)
    p.add_argument("--uninstrumented", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    result = compare(args.instrumented, args.uninstrumented)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{result['scenario_id']}: instrumented/uninstrumented recipient outcomes and body digests match")


if __name__ == "__main__":
    main()
