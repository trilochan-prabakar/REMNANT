#!/usr/bin/env python3
"""Reconcile no-follower Varnish T2 first-chunk-size diagnostics."""
from __future__ import annotations
import argparse, json, statistics
from pathlib import Path

SCENARIOS = {
    "8k": "E10-T2-follower-matrix-none-8k",
    "16k": "V12-no-follower-t2-first-chunk-16k",
    "24k": "V12-no-follower-t2-first-chunk-24k",
    "32k": "V12-no-follower-t2-first-chunk-32k",
}

def summarize(root: Path, attempts: int) -> dict:
    sizes = {}
    for size, folder_name in SCENARIOS.items():
        c = {"scheduled_attempts": attempts, "attempt_records": 0, "analysis_reports": 0,
             "valid_trial_reports": 0, "incomplete_attempts": 0, "runner_nonzero": 0,
             "barrier_timeouts": 0, "first_chunk_observed": 0,
             "first_chunk_after_barrier_timeout": 0, "first_chunk_latency_ms": []}
        for i in range(1, attempts + 1):
            folder = root / f"attempt-{i}" / folder_name
            sp, rp = folder / "schedule-execution.json", folder / "analysis-report.json"
            if sp.exists():
                c["attempt_records"] += 1
                if json.loads(sp.read_text()).get("runner_exit_code") != 0:
                    c["runner_nonzero"] += 1
            if rp.exists():
                c["analysis_reports"] += 1
                report = json.loads(rp.read_text())
                rows = report.get("results", [])
                validity = report.get("summary", {}).get("trial_validity", {})
                if len(rows) == 1 and int(validity.get("valid", 0)) == 1:
                    c["valid_trial_reports"] += 1
            else:
                c["incomplete_attempts"] += 1
            for event_path in sorted(folder.glob("trial-*.jsonl")):
                ev = [json.loads(line) for line in event_path.read_text().splitlines() if line.strip()]
                starts = [x for x in ev if x.get("event_type") == "trial_started"]
                fails = [x for x in ev if x.get("event_type") == "schedule_observation_failed"]
                chunks = [x for x in ev if x.get("event_type") == "response_chunk_observed"]
                c["barrier_timeouts"] += bool(fails)
                if chunks:
                    first = chunks[0]
                    c["first_chunk_observed"] += 1
                    c["first_chunk_after_barrier_timeout"] += bool(fails and first["sequence"] > fails[0]["sequence"])
                    if starts:
                        ms = (first["monotonic_ns"] - starts[0]["monotonic_ns"]) / 1_000_000
                        c["first_chunk_latency_ms"].append(round(ms, 3))
        lat = c["first_chunk_latency_ms"]
        c["first_chunk_latency_summary_ms"] = {
            "count": len(lat), "min": min(lat) if lat else None,
            "median": statistics.median(lat) if lat else None, "max": max(lat) if lat else None}
        sizes[size] = c
    return {"expected_attempts_per_size": attempts, "sizes": sizes}

def render(data: dict) -> str:
    lines = ["# Phase 12 no-follower T2 first-chunk-size sweep", "",
             f"Scheduled attempts per size: **{data['expected_attempts_per_size']}**.", "",
             "| First chunk | Valid reports | Incomplete | Runner nonzero | Barrier timeouts | Chunk observed after timeout |",
             "|---|---:|---:|---:|---:|---:|"]
    for size, c in data["sizes"].items():
        lines.append(f"| {size} | {c['valid_trial_reports']} | {c['incomplete_attempts']} | {c['runner_nonzero']} | {c['barrier_timeouts']} | {c['first_chunk_after_barrier_timeout']} |")
    lines.extend(["", "## First-chunk latency (ms)", ""])
    for size, c in data["sizes"].items():
        x = c["first_chunk_latency_summary_ms"]
        lines.append(f"- **{size}:** n={x['count']}, min={x['min']}, median={x['median']}, max={x['max']}")
    lines.extend(["", "## Interpretation limits", "",
                  "- All cohorts have no followers; this isolates the leader's client-visible barrier.",
                  "- Missing reports remain incomplete attempts, not correctness failures.",
                  "- Runner timestamps measure client observation, not Varnish-internal state.",
                  "- A chunk observed after timeout is late and does not pass the barrier.",
                  "- Results are specific to the pinned image, VCL, fixture and runner.", ""])
    return "\n".join(lines)

def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("--root",type=Path,required=True); p.add_argument("--attempts",type=int,default=30); a=p.parse_args()
    data=summarize(a.root,a.attempts); a.root.mkdir(parents=True,exist_ok=True)
    (a.root/"summary.json").write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    (a.root/"summary.md").write_text(render(data))
    missing=[k for k,v in data["sizes"].items() if v["attempt_records"]!=a.attempts]
    if missing: print("missing attempt records: "+", ".join(missing)); return 2
    print(render(data)); return 0

if __name__ == "__main__":
    raise SystemExit(main())
