#!/usr/bin/env python3
"""Reconcile Phase 13 balanced-order Varnish T2 first-chunk replication."""
from __future__ import annotations
import argparse, json, statistics
from collections import Counter
from pathlib import Path

SCENARIOS = {
    "8k": "E10-T2-follower-matrix-none-8k",
    "16k": "V12-no-follower-t2-first-chunk-16k",
    "24k": "V12-no-follower-t2-first-chunk-24k",
    "32k": "V12-no-follower-t2-first-chunk-32k",
}

def summarize(root: Path, blocks: int) -> dict:
    result = {"expected_blocks": blocks, "expected_attempts_per_size": blocks, "sizes": {}, "order_integrity": {"blocks_with_four_records": 0, "position_counts": {k: [0,0,0,0] for k in SCENARIOS}, "errors": []}}
    name_to_size = {v:k for k,v in SCENARIOS.items()}
    for size, name in SCENARIOS.items():
        result["sizes"][size] = {"scheduled_attempts": blocks, "schedule_records": 0, "valid_trial_reports": 0, "incomplete_attempts": 0, "runner_nonzero": 0, "barrier_timeouts": 0, "late_first_chunk": 0, "latencies_ms": [], "position_counts": [0,0,0,0]}
    for block in range(1, blocks+1):
        base = root / f"attempt-{block}"
        order_path = base / "execution-order.jsonl"
        records = []
        if order_path.exists():
            for line in order_path.read_text().splitlines():
                if line.strip():
                    records.append(json.loads(line))
        if len(records) == 4:
            result["order_integrity"]["blocks_with_four_records"] += 1
        else:
            result["order_integrity"]["errors"].append(f"block {block}: expected 4 order records, got {len(records)}")
        seen = set()
        for rec in records:
            name = rec.get("scenario")
            pos = rec.get("position")
            if name not in name_to_size or pos not in (0,1,2,3):
                result["order_integrity"]["errors"].append(f"block {block}: invalid order record {rec}")
                continue
            size = name_to_size[name]
            if name in seen:
                result["order_integrity"]["errors"].append(f"block {block}: duplicate scenario {name}")
            seen.add(name)
            result["order_integrity"]["position_counts"][size][pos] += 1
            result["sizes"][size]["position_counts"][pos] += 1
        if seen != set(SCENARIOS.values()):
            result["order_integrity"]["errors"].append(f"block {block}: scenario set incomplete")
        for size, name in SCENARIOS.items():
            folder = base / name
            schedule = folder / "schedule-execution.json"
            report = folder / "analysis-report.json"
            c = result["sizes"][size]
            if schedule.exists():
                c["schedule_records"] += 1
                data = json.loads(schedule.read_text())
                if data.get("runner_exit_code") != 0:
                    c["runner_nonzero"] += 1
            if report.exists():
                data = json.loads(report.read_text())
                validity = data.get("summary", {}).get("trial_validity", {})
                rows = data.get("results", [])
                if len(rows) == 1 and int(validity.get("valid", 0)) == 1:
                    c["valid_trial_reports"] += 1
                else:
                    c["incomplete_attempts"] += 1
            else:
                c["incomplete_attempts"] += 1
            for event_path in sorted(folder.glob("trial-*.jsonl")):
                events = [json.loads(line) for line in event_path.read_text().splitlines() if line.strip()]
                starts = [e for e in events if e.get("event_type") == "trial_started"]
                failures = [e for e in events if e.get("event_type") == "schedule_observation_failed"]
                chunks = [e for e in events if e.get("event_type") == "response_chunk_observed"]
                c["barrier_timeouts"] += bool(failures)
                if chunks and starts:
                    first = chunks[0]
                    c["late_first_chunk"] += bool(failures and first.get("sequence",0) > failures[0].get("sequence",0))
                    c["latencies_ms"].append(round((first["monotonic_ns"]-starts[0]["monotonic_ns"])/1_000_000,3))
    for c in result["sizes"].values():
        lat = c.pop("latencies_ms")
        c["first_chunk_latency_ms"] = {"count":len(lat),"min":min(lat) if lat else None,"median":statistics.median(lat) if lat else None,"max":max(lat) if lat else None}
    return result

def render(data: dict) -> str:
    lines = ["# Phase 13 balanced-order no-follower Varnish T2 replication", "", f"Blocks: **{data['expected_blocks']}**; scheduled attempts per size: **{data['expected_attempts_per_size']}**.", "",
             "| Size | Valid reports | Incomplete | Barrier timeouts | Late first chunks | Position 1 | Position 2 | Position 3 | Position 4 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for size,c in data["sizes"].items():
        p=c["position_counts"]
        lines.append(f"| {size} | {c['valid_trial_reports']} | {c['incomplete_attempts']} | {c['barrier_timeouts']} | {c['late_first_chunk']} | {p[0]} | {p[1]} | {p[2]} | {p[3]} |")
    lines.extend(["", f"Order-integrity errors: **{len(data['order_integrity']['errors'])}**.", "", "## Interpretation limits", "",
                  "- All attempts use the same no-follower fixture and pinned proxy configuration.",
                  "- Each size is rotated through all four execution positions across blocks; position counts should be 7 or 8 per cell.",
                  "- Missing/invalid reports remain incomplete attempts, not correctness failures.",
                  "- A first chunk observed after the barrier timeout does not pass the barrier.",
                  "- Runner timestamps measure client observation, not Varnish-internal state.",
                  "- Results are configuration-specific and do not prove an internal buffering or waiter mechanism.", ""])
    return "\n".join(lines)

def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("--root",type=Path,required=True); p.add_argument("--blocks",type=int,default=30); a=p.parse_args()
    data=summarize(a.root,a.blocks); a.root.mkdir(parents=True,exist_ok=True)
    (a.root/"summary.json").write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    (a.root/"summary.md").write_text(render(data))
    errors=data["order_integrity"]["errors"]
    if errors or any(v["schedule_records"] != a.blocks for v in data["sizes"].values()):
        print(render(data)); print("\n".join(errors)); return 2
    expected = [7,8]
    if any(n not in expected for v in data["order_integrity"]["position_counts"].values() for n in v):
        print("position balance failed"); return 2
    print(render(data)); return 0

if __name__ == "__main__":
    raise SystemExit(main())
