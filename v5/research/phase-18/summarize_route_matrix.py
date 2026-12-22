#!/usr/bin/env python3
"""Reconcile Phase 18 direct-origin versus Varnish route-control attempts."""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{number}: invalid JSON: {exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{number}: expected JSON object")
            rows.append(value)
    return rows


def first_event(events: list[dict[str, Any]], event_type: str) -> dict[str, Any] | None:
    matches = [event for event in events if event.get("event_type") == event_type]
    return min(matches, key=lambda event: int(event.get("sequence", 0))) if matches else None


def percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = round((len(ordered) - 1) * fraction)
    return ordered[index]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--schedule", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    schedule = json.loads(args.schedule.read_text(encoding="utf-8"))
    expected = int(schedule["attempts_scheduled"])
    errors: list[str] = []
    rows: list[dict[str, Any]] = []
    positions: dict[str, list[int]] = defaultdict(list)
    seen_attempts = set()

    for block in schedule["blocks_detail"]:
        block_number = int(block["block"])
        block_path = root / "generated" / Path(block["order_file"]).name
        if not block_path.is_file():
            errors.append(f"missing block manifest: {block_path}")
            continue
        entries = read_jsonl(block_path)
        if len(entries) != int(schedule["cells_per_block"]):
            errors.append(f"block {block_number}: expected {schedule['cells_per_block']} entries, got {len(entries)}")
        cells = [entry.get("cell") for entry in entries]
        if len(set(cells)) != len(cells) or set(cells) != {cell["cell"] for cell in schedule["cells"]}:
            errors.append(f"block {block_number}: cell set is incomplete or duplicated")
        for entry in entries:
            route, size = entry["route"], entry["size"]
            cell = entry["cell"]
            position = int(entry["position"])
            positions[cell].append(position)
            key = (block_number, position)
            if key in seen_attempts:
                errors.append(f"duplicate block/position: {key}")
            seen_attempts.add(key)
            scenario_id = f"P18_{size}"
            attempt = root / "attempts" / f"block-{block_number:02d}-position-{position:02d}" / scenario_id
            route_path = attempt / "route-manifest.json"
            execution_path = attempt / "schedule-execution.json"
            runner_files = sorted(attempt.glob("trial-*.jsonl"))
            origin_files = sorted(attempt.glob("origin-trial-*.jsonl"))
            if not route_path.is_file():
                errors.append(f"{cell} block {block_number}: missing route manifest")
                route_manifest = {}
            else:
                route_manifest = json.loads(route_path.read_text(encoding="utf-8"))
                if route_manifest.get("route") != route or route_manifest.get("scenario_id") != scenario_id:
                    errors.append(f"{cell} block {block_number}: route manifest mismatch")
            if not execution_path.is_file():
                errors.append(f"{cell} block {block_number}: missing schedule-execution.json")
                execution = {}
            else:
                execution = json.loads(execution_path.read_text(encoding="utf-8"))
                if execution.get("scenario") != scenario_id:
                    errors.append(f"{cell} block {block_number}: execution scenario mismatch")
            if len(runner_files) != 1:
                errors.append(f"{cell} block {block_number}: expected one runner event file, got {len(runner_files)}")
            if len(origin_files) != 1:
                errors.append(f"{cell} block {block_number}: expected one origin event file, got {len(origin_files)}")
            runner_events = read_jsonl(runner_files[0]) if len(runner_files) == 1 else []
            origin_events = read_jsonl(origin_files[0]) if len(origin_files) == 1 else []

            headers = first_event(runner_events, "leader_headers_observed")
            wait_started = first_event(runner_events, "t2_first_chunk_wait_started")
            first_chunk = first_event(runner_events, "response_chunk_observed")
            barrier = first_event(runner_events, "leader_first_chunk_observed")
            failed = first_event(runner_events, "schedule_observation_failed")
            origin_received = first_event(origin_events, "origin_request_received")
            origin_chunk = first_event(origin_events, "origin_chunk_sent")
            wait_ns = int(wait_started["monotonic_ns"]) if wait_started else None
            chunk_ns = int(first_chunk["monotonic_ns"]) if first_chunk else None
            failed_ns = int(failed["monotonic_ns"]) if failed else None
            timeout_ms = int(wait_started.get("payload", {}).get("timeout_ms", 5000)) if wait_started else 5000
            latency_ms = (chunk_ns - wait_ns) / 1_000_000 if wait_ns is not None and chunk_ns is not None else None
            late_after_timeout = bool(failed_ns is not None and chunk_ns is not None and chunk_ns > failed_ns)
            timeout_reason = failed.get("payload", {}).get("reason") if failed else None
            analysis_present = (attempt / "analysis-report.json").is_file()
            rows.append({
                "block": block_number,
                "position": position,
                "cell": cell,
                "route": route,
                "size": size,
                "scenario_id": scenario_id,
                "runner_exit_code": execution.get("runner_exit_code"),
                "analysis_present": analysis_present,
                "headers_observed": headers is not None,
                "origin_request_received": origin_received is not None,
                "origin_first_chunk_event": origin_chunk is not None,
                "wait_started": wait_started is not None,
                "wait_timeout_ms": timeout_ms,
                "first_chunk_observed": first_chunk is not None,
                "barrier_passed": barrier is not None,
                "barrier_timeout": failed is not None and "first body chunk before T2 followers" in str(timeout_reason),
                "timeout_reason": timeout_reason,
                "first_chunk_wait_latency_ms": latency_ms,
                "first_chunk_after_timeout": late_after_timeout,
                "late_chunk_delay_ms": (chunk_ns - failed_ns) / 1_000_000 if late_after_timeout else None,
            })

    if len(rows) != expected:
        errors.append(f"expected {expected} attempt rows, reconciled {len(rows)}")
    for cell, values in positions.items():
        if len(values) != int(schedule["blocks"]):
            errors.append(f"{cell}: expected {schedule['blocks']} positions, got {len(values)}")
        if set(values) != set(range(int(schedule["cells_per_block"]))):
            errors.append(f"{cell}: execution positions are not balanced across blocks")

    columns = list(rows[0]) if rows else []
    with (root / "phase18-attempt-results.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["cell"]].append(row)
    cells_summary = []
    for cell, group in sorted(grouped.items()):
        latencies = [float(row["first_chunk_wait_latency_ms"]) for row in group if row["first_chunk_wait_latency_ms"] is not None]
        cells_summary.append({
            "cell": cell,
            "route": group[0]["route"],
            "size": group[0]["size"],
            "scheduled": len(group),
            "headers_observed": sum(row["headers_observed"] for row in group),
            "origin_requests_received": sum(row["origin_request_received"] for row in group),
            "origin_first_chunk_events": sum(row["origin_first_chunk_event"] for row in group),
            "wait_started": sum(row["wait_started"] for row in group),
            "first_chunks_observed": sum(row["first_chunk_observed"] for row in group),
            "barrier_passes": sum(row["barrier_passed"] for row in group),
            "barrier_timeouts": sum(row["barrier_timeout"] for row in group),
            "late_chunks_after_timeout": sum(row["first_chunk_after_timeout"] for row in group),
            "latency_observations": len(latencies),
            "latency_min_ms": min(latencies) if latencies else None,
            "latency_median_ms": statistics.median(latencies) if latencies else None,
            "latency_p90_ms": percentile(latencies, 0.90),
            "latency_max_ms": max(latencies) if latencies else None,
        })

    summary = {
        "phase": 18,
        "design": "blocked direct-origin versus Varnish route comparison; no-follower T2",
        "expected_attempts": expected,
        "attempt_rows": len(rows),
        "cells": cells_summary,
        "integrity_errors": errors,
        "interpretation_limit": (
            "Route contrasts compare a direct-origin control with the full Varnish-path/topology interaction. "
            "Runner monotonic timestamps describe client-side stream observations only; origin write/flush "
            "events do not prove delivery, and no proxy-internal mechanism is inferred."
        ),
    }
    (root / "phase18-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = [
        "# Phase 18 — Direct-origin versus Varnish route comparison",
        "",
        f"Scheduled attempts: **{expected}**; reconciled rows: **{len(rows)}**.",
        "",
        "| Route | First chunk | Scheduled | Headers | Origin first-chunk events | First chunks observed | T2 barrier passes | T2 timeouts | Late chunks | Median wait latency (ms) | P90 (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cell in cells_summary:
        lines.append(
            f"| {cell['route']} | {cell['size']} | {cell['scheduled']} | {cell['headers_observed']} | "
            f"{cell['origin_first_chunk_events']} | {cell['first_chunks_observed']} | {cell['barrier_passes']} | "
            f"{cell['barrier_timeouts']} | {cell['late_chunks_after_timeout']} | "
            f"{cell['latency_median_ms'] if cell['latency_median_ms'] is not None else 'n/a'} | "
            f"{cell['latency_p90_ms'] if cell['latency_p90_ms'] is not None else 'n/a'} |"
        )
    lines += [
        "",
        "Latency is calculated from runner-process monotonic timestamps between the explicit T2 wait-start event and the first client-side response-stream read. Negative values indicate the stream read was already observed before the wait-start marker was emitted.",
        "",
        "Incomplete attempts remain in scheduled denominators. Direct-origin is a harness/path control, not a proxy capability result. No origin-to-proxy or proxy-to-client delivery is inferred from origin write/flush events.",
        "",
        "Integrity errors: " + (", ".join(errors) if errors else "none") + ".",
        "",
    ]
    (root / "phase18-summary.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "expected_attempts": expected,
        "attempt_rows": len(rows),
        "cells": len(cells_summary),
        "integrity_errors": errors,
    }, indent=2))
    return 2 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
