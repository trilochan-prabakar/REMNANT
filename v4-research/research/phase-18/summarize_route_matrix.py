#!/usr/bin/env python3
"""Reconcile Phase 18 direct-origin versus Varnish route-control attempts."""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

PINNED_VARNISH = "varnish:9.1.0@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff"
EXPECTED_URLS = {
    "direct_origin": "http://127.0.0.1:8088",
    "varnish": "http://127.0.0.1:8084",
}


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
    return ordered[round((len(ordered) - 1) * fraction)]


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
    seen_attempts: set[tuple[int, int]] = set()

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
        expected_cells = {cell["cell"] for cell in schedule["cells"]}
        if len(set(cells)) != len(cells) or set(cells) != expected_cells:
            errors.append(f"block {block_number}: cell set is incomplete or duplicated")

        for entry in entries:
            route, size, cell = entry["route"], entry["size"], entry["cell"]
            position = int(entry["position"])
            positions[cell].append(position)
            key = (block_number, position)
            if key in seen_attempts:
                errors.append(f"duplicate block/position: {key}")
            seen_attempts.add(key)
            scenario_id = f"P18_{size}"
            attempt = root / "attempts" / f"block-{block_number:02d}-position-{position:02d}" / scenario_id
            route_path, execution_path = attempt / "route-manifest.json", attempt / "schedule-execution.json"
            runner_files, origin_files = sorted(attempt.glob("trial-*.jsonl")), sorted(attempt.glob("origin-trial-*.jsonl"))

            route_manifest: dict[str, Any] = {}
            if not route_path.is_file():
                errors.append(f"{cell} block {block_number}: missing route manifest")
            else:
                route_manifest = json.loads(route_path.read_text(encoding="utf-8"))
                if route_manifest.get("route") != route or route_manifest.get("scenario_id") != scenario_id:
                    errors.append(f"{cell} block {block_number}: route manifest mismatch")
                if route_manifest.get("proxy_url") != EXPECTED_URLS.get(route):
                    errors.append(f"{cell} block {block_number}: unexpected route URL")
                if route_manifest.get("proxy_image") != PINNED_VARNISH:
                    errors.append(f"{cell} block {block_number}: unexpected proxy image reference")
                if route_manifest.get("origin_data_port_published") is not True:
                    errors.append(f"{cell} block {block_number}: direct-origin port publication not recorded")

            execution: dict[str, Any] = {}
            if not execution_path.is_file():
                errors.append(f"{cell} block {block_number}: missing schedule-execution.json")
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

            # These two events are emitted by the same capture_request task:
            # response_headers_observed precedes its first response_chunk_observed.
            # The later T2 wait-entry marker is deliberately not used for latency.
            response_headers = first_event(runner_events, "response_headers_observed")
            first_chunk = first_event(runner_events, "response_chunk_observed")
            wait_entry = first_event(runner_events, "t2_first_chunk_barrier_wait_entered")
            barrier = first_event(runner_events, "leader_first_chunk_observed")
            failed = first_event(runner_events, "schedule_observation_failed")
            origin_received = first_event(origin_events, "origin_request_received")
            origin_chunk = first_event(origin_events, "origin_chunk_sent")

            header_ns = int(response_headers["monotonic_ns"]) if response_headers else None
            chunk_ns = int(first_chunk["monotonic_ns"]) if first_chunk else None
            failed_ns = int(failed["monotonic_ns"]) if failed else None
            header_to_chunk_ms = (
                (chunk_ns - header_ns) / 1_000_000
                if header_ns is not None and chunk_ns is not None else None
            )
            if header_to_chunk_ms is not None and header_to_chunk_ms < 0:
                errors.append(f"{cell} block {block_number}: first body chunk timestamp precedes response headers")
            late_after_timeout = bool(failed_ns is not None and chunk_ns is not None and chunk_ns > failed_ns)
            late_delay_ms = (chunk_ns - failed_ns) / 1_000_000 if late_after_timeout else None
            timeout_reason = failed.get("payload", {}).get("reason") if failed else None
            is_t2_timeout = failed is not None and "first body chunk before T2 followers" in str(timeout_reason)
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
                "response_headers_observed": response_headers is not None,
                "origin_request_received": origin_received is not None,
                "origin_first_chunk_event": origin_chunk is not None,
                "t2_wait_entry_marker": wait_entry is not None,
                "first_chunk_observed": first_chunk is not None,
                "barrier_passed": barrier is not None,
                "barrier_timeout": is_t2_timeout,
                "timeout_reason": timeout_reason,
                "header_to_first_chunk_ms": header_to_chunk_ms,
                "first_chunk_after_timeout": late_after_timeout,
                "late_chunk_delay_after_timeout_ms": late_delay_ms,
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
        pass_latencies = [
            float(row["header_to_first_chunk_ms"])
            for row in group if row["barrier_passed"] and row["header_to_first_chunk_ms"] is not None
        ]
        late_delays = [
            float(row["late_chunk_delay_after_timeout_ms"])
            for row in group if row["late_chunk_delay_after_timeout_ms"] is not None
        ]
        cells_summary.append({
            "cell": cell,
            "route": group[0]["route"],
            "size": group[0]["size"],
            "scheduled": len(group),
            "response_headers_observed": sum(row["response_headers_observed"] for row in group),
            "origin_requests_received": sum(row["origin_request_received"] for row in group),
            "origin_first_chunk_events": sum(row["origin_first_chunk_event"] for row in group),
            "first_chunks_observed": sum(row["first_chunk_observed"] for row in group),
            "barrier_passes": sum(row["barrier_passed"] for row in group),
            "barrier_timeouts": sum(row["barrier_timeout"] for row in group),
            "late_chunks_after_timeout": sum(row["first_chunk_after_timeout"] for row in group),
            "pass_latency_observations": len(pass_latencies),
            "pass_header_to_first_chunk_median_ms": statistics.median(pass_latencies) if pass_latencies else None,
            "pass_header_to_first_chunk_p90_ms": percentile(pass_latencies, 0.90),
            "pass_header_to_first_chunk_max_ms": max(pass_latencies) if pass_latencies else None,
            "late_chunk_delay_observations": len(late_delays),
            "late_chunk_delay_median_ms": statistics.median(late_delays) if late_delays else None,
            "late_chunk_delay_min_ms": min(late_delays) if late_delays else None,
            "late_chunk_delay_max_ms": max(late_delays) if late_delays else None,
        })

    summary = {
        "phase": 18,
        "design": "blocked direct-origin versus Varnish route comparison; no-follower T2",
        "expected_attempts": expected,
        "attempt_rows": len(rows),
        "cells": cells_summary,
        "integrity_errors": errors,
        "timing_method": (
            "Header-to-first-chunk latency uses response_headers_observed and the first response_chunk_observed "
            "from the same runner capture_request task. Pass-only latency is reported separately from chunks "
            "observed after a T2 timeout. The t2_first_chunk_barrier_wait_entered event is a later control-flow marker "
            "and is not used as a first-chunk timing origin."
        ),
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
        "| Route | First chunk | Scheduled | Headers | Origin first-chunk events | Client chunks observed | T2 passes | T2 timeouts | Late chunks | Pass median header-to-chunk (ms) | Late median after timeout (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cell in cells_summary:
        lines.append(
            f"| {cell['route']} | {cell['size']} | {cell['scheduled']} | {cell['response_headers_observed']} | "
            f"{cell['origin_first_chunk_events']} | {cell['first_chunks_observed']} | {cell['barrier_passes']} | "
            f"{cell['barrier_timeouts']} | {cell['late_chunks_after_timeout']} | "
            f"{cell['pass_header_to_first_chunk_median_ms'] if cell['pass_header_to_first_chunk_median_ms'] is not None else 'n/a'} | "
            f"{cell['late_chunk_delay_median_ms'] if cell['late_chunk_delay_median_ms'] is not None else 'n/a'} |"
        )
    lines += [
        "",
        "Pass latency is measured from response_headers_observed to the first response_chunk_observed event in the same runner request task. Late-chunk delay is measured from schedule_observation_failed to the first subsequent response_chunk_observed event. These are client-side observations, not proxy-internal timings.",
        "",
        "The t2_first_chunk_barrier_wait_entered event is emitted after response headers have been observed by the coordinator; the request task may already have read the first body chunk. It is therefore a control-flow marker and is not used as the timing origin.",
        "",
        "Incomplete attempts remain in scheduled denominators. Direct-origin is a harness/path control, not a proxy capability result. Origin write/flush events do not prove delivery to the proxy or client.",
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
