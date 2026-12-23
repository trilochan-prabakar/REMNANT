#!/usr/bin/env python3
"""Independent recipient-level audit for the Phase 20 cross-proxy campaign."""
from __future__ import annotations
import argparse
import collections
import json
from pathlib import Path
import yaml

EXPECTED = {
    ("ats", "E10_P20_ATS_MIXED_T1"): ("T1", {"follower-same-tenant": "correct_fallback", "follower-cross-tenant": "correct_partition"}),
    ("ats", "E10_P20_ATS_ALL_INELIGIBLE_T1"): ("T1", {"follower-cross-tenant-b": "correct_partition", "follower-cross-tenant-c": "correct_partition"}),
    ("ats", "E10_P20_MIXED_T2"): ("T2", {"follower-same-tenant": "correct_fallback", "follower-cross-tenant": "correct_partition"}),
    ("ats", "E10_P20_ALL_INELIGIBLE_T2"): ("T2", {"follower-cross-tenant-b": "correct_partition", "follower-cross-tenant-c": "correct_partition"}),
    ("trickster", "E10_P20_MIXED_T2"): ("T2", {"follower-same-tenant": "correct_reuse", "follower-cross-tenant": "correct_partition"}),
    ("trickster", "E10_P20_ALL_INELIGIBLE_T2"): ("T2", {"follower-cross-tenant-b": "correct_partition", "follower-cross-tenant-c": "correct_partition"}),
}

def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def verify_cell(artifact_root: Path, scenario_dir: Path, proxy: str, scenario_name: str) -> dict:
    scenario_path = scenario_dir / scenario_name
    scenario = yaml.safe_load(scenario_path.read_text(encoding="utf-8"))
    phase, expected = EXPECTED[(proxy, scenario["scenario_id"])]
    cell = artifact_root / proxy / scenario_path.name.removesuffix(".example.yaml")
    if not cell.is_dir():
        raise ValueError(f"missing artifact cell directory: {cell}")
    report = read_json(cell / "analysis-report.json")
    execution = read_json(cell / "schedule-execution.json")
    provenance = read_json(cell / "provenance.json")
    reps = int(scenario["repetitions"])
    if reps != 30:
        raise ValueError(f"expected frozen repetitions=30, got {reps}")
    if execution.get("runner_exit_code") != 0 or execution.get("analysis_present") is not True:
        raise ValueError(f"runner/analysis execution incomplete: {execution}")
    summary = report["summary"]
    if summary.get("recipient_results") != reps * 3 or summary.get("trial_validity", {}).get("valid") != reps * 3:
        raise ValueError(f"expected {reps*3} valid rows, got {summary}")
    rows = report["results"]
    if len(rows) != reps * 3:
        raise ValueError("analysis result row count mismatch")
    by_rep = collections.defaultdict(dict)
    for row in rows:
        by_rep[int(row["repetition"])][row["recipient_id"]] = row
    recipients = {scenario["cohort"]["leader"]["recipient_id"], *(f["recipient_id"] for f in scenario["cohort"]["followers"])}
    if set(by_rep) != set(range(1, reps + 1)):
        raise ValueError("repetition set is incomplete")
    for repetition, recipient_rows in by_rep.items():
        if set(recipient_rows) != recipients:
            raise ValueError(f"rep {repetition}: recipient set mismatch")
        for rid, row in recipient_rows.items():
            if row.get("phase") != phase:
                raise ValueError(f"rep {repetition} {rid}: wrong phase {row.get('phase')}")
            if row.get("completion") != "complete" or row.get("status_code") != 200 or not row.get("body_bytes"):
                raise ValueError(f"rep {repetition} {rid}: incomplete/non-200 response")
            if row.get("body_sha256") != row.get("expected_body_sha256"):
                raise ValueError(f"rep {repetition} {rid}: expected-body digest mismatch")
        leader_id = scenario["cohort"]["leader"]["recipient_id"]
        if recipient_rows[leader_id].get("outcome") != "inconclusive":
            raise ValueError(f"rep {repetition}: leader baseline changed")
        for rid, outcome in expected.items():
            if recipient_rows[rid].get("outcome") != outcome:
                raise ValueError(f"rep {repetition} {rid}: expected {outcome}, got {recipient_rows[rid].get('outcome')}")
    runner_files = sorted(cell.glob("trial-*.jsonl"))
    origin_files = sorted(cell.glob("origin-trial-*.jsonl"))
    if len(runner_files) != reps or len(origin_files) != reps:
        raise ValueError(f"expected {reps} runner and origin JSONL files, got {len(runner_files)}/{len(origin_files)}")
    if not provenance.get("images") or not provenance.get("scenario", {}).get("sha256"):
        raise ValueError("incomplete provenance manifest")
    return {
        "proxy": proxy, "scenario_id": scenario["scenario_id"], "phase": phase,
        "valid_trials": reps, "recipient_rows": len(rows),
        "outcomes": dict(summary["outcomes"]), "expected_follower_outcomes": expected,
        "runner_event_files": len(runner_files), "origin_event_files": len(origin_files),
        "scenario_sha256": provenance["scenario"]["sha256"],
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--artifact-root", type=Path, required=True)
    p.add_argument("--scenario-dir", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--cell", action="append", required=True, help="proxy:scenario-filename")
    args = p.parse_args()
    cells = []
    for item in args.cell:
        proxy, name = item.split(":", 1)
        if proxy not in {"ats", "trickster"}:
            raise SystemExit(f"unsupported proxy key: {proxy}")
        try:
            cells.append(verify_cell(args.artifact_root, args.scenario_dir, proxy, name))
        except Exception as exc:
            raise SystemExit(f"{proxy}/{name}: {exc}") from exc
    result = {
        "schema_version": "1.0.0", "cells": cells,
        "total_valid_trials": sum(c["valid_trials"] for c in cells),
        "total_valid_recipient_rows": sum(c["recipient_rows"] for c in cells),
        "claim_boundary": "Recipient-level outcomes for pinned ATS 10.2.1 and Trickster 2.2.0 configurations only. ATS cache/log signals are not direct attachment evidence. Trickster Phase 19 AddClient registration is a separate call-site observation and does not prove complete stream delivery.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"verified {len(cells)} cells, {result['total_valid_trials']} trials, {result['total_valid_recipient_rows']} recipient rows")

if __name__ == "__main__":
    main()
