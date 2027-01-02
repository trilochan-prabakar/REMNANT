#!/usr/bin/env python3
"""Summarize Phase 17 attempt-level T2 observation-timeout evidence."""
from __future__ import annotations

import argparse
import json
import statistics
from datetime import datetime
from pathlib import Path


def utc(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def events(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def first(items: list[dict], event_type: str) -> dict | None:
    return next((item for item in items if item.get("event_type") == event_type), None)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True, help="Phase 17 artifact root")
    parser.add_argument("--generated", type=Path, required=True, help="Generated scenario/schedule directory")
    args = parser.parse_args()
    root, generated = args.root, args.generated
    schedule = json.loads((generated / "phase17-schedule.json").read_text())
    rows: list[dict] = []
    errors: list[str] = []

    for block in range(1, int(schedule["blocks"]) + 1):
        order_path = generated / f"block-{block:02d}-order.jsonl"
        if not order_path.is_file():
            errors.append(f"block {block}: execution-order record missing")
            continue
        order = [json.loads(line) for line in order_path.read_text().splitlines() if line.strip()]
        if len(order) != int(schedule["cells_per_block"]):
            errors.append(f"block {block}: expected {schedule['cells_per_block']} scheduled cells, found {len(order)}")
        for planned in order:
            cell = planned["cell"]
            attempt_dir = root / f"attempt-{block:02d}" / cell
            report_path = attempt_dir / "analysis-report.json"
            runner_files = sorted(attempt_dir.glob("trial-*.jsonl"))
            origin_files = sorted(attempt_dir.glob("origin-trial-*.jsonl"))
            execution_path = attempt_dir / "schedule-execution.json"
            execution = json.loads(execution_path.read_text()) if execution_path.is_file() else {}
            report_valid = False
            if report_path.is_file():
                report = json.loads(report_path.read_text())
                validity = report.get("summary", {}).get("trial_validity", {})
                report_valid = int(validity.get("valid", 0)) == 1 and len(report.get("results", [])) == 1
            runner = events(runner_files[0]) if runner_files else []
            origin = events(origin_files[0]) if origin_files else []
            timeout_event = first(runner, "schedule_observation_failed")
            headers_event = first(runner, "leader_headers_observed")
            response_event = first(runner, "response_chunk_observed")
            leader_event = first(runner, "leader_first_chunk_observed")
            origin_event = next(
                (event for event in origin if event.get("event_type") == "origin_chunk_sent"
                 and event.get("payload", {}).get("chunk_index") == 0),
                None,
            )
            timeout_time = utc(timeout_event.get("occurred_at_utc")) if timeout_event else None
            response_time = utc(response_event.get("occurred_at_utc")) if response_event else None
            late_ms = (response_time - timeout_time).total_seconds() * 1000 if timeout_time and response_time else None
            if not execution_path.is_file():
                errors.append(f"{block}/{cell}: schedule-execution.json missing")
            elif execution.get("scenario") != cell:
                errors.append(f"{block}/{cell}: schedule-execution scenario identity mismatch")
            if len(runner_files) != 1:
                errors.append(f"{block}/{cell}: expected exactly one runner event file, found {len(runner_files)}")
            if len(origin_files) != 1:
                errors.append(f"{block}/{cell}: expected exactly one origin event file, found {len(origin_files)}")
            rows.append({
                "block": block,
                "position": int(planned["position"]),
                "cell": cell,
                "size": planned["size"],
                "follower_observation_ms": int(planned["follower_observation_ms"]),
                "report_valid": report_valid,
                "runner_exit_code": execution.get("runner_exit_code"),
                "analysis_present": execution.get("analysis_present", False),
                "origin_request_received": first(origin, "origin_request_received") is not None,
                "barrier_passed": leader_event is not None,
                "barrier_timeout": timeout_event is not None,
                "timeout_reason": (timeout_event.get("payload", {}).get("reason", "") if timeout_event else ""),
                "leader_headers_observed": headers_event is not None,
                "response_chunk_observed": response_event is not None,
                "response_chunk_after_timeout": bool(late_ms is not None and late_ms > 0),
                "response_chunk_after_timeout_ms": round(late_ms, 3) if late_ms is not None else None,
                "origin_first_chunk_event": origin_event is not None,
                "first_chunk_bytes": (leader_event or response_event or {}).get("payload", {}).get("bytes"),
                "runner_event_file": runner_files[0].name if runner_files else "",
                "origin_event_file": origin_files[0].name if origin_files else "",
            })

    expected = int(schedule["attempts_scheduled"])
    if len(rows) != expected:
        errors.append(f"expected {expected} attempt rows, found {len(rows)}")
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(f"{row['size']}/{row['follower_observation_ms']}", []).append(row)

    cells = []
    for cell in schedule["cells"]:
        key = f"{cell['size']}/{cell['follower_observation_ms']}"
        group = grouped.get(key, [])
        late = [row["response_chunk_after_timeout_ms"] for row in group if row["response_chunk_after_timeout_ms"] is not None]
        cells.append({
            "size": cell["size"],
            "follower_observation_ms": cell["follower_observation_ms"],
            "scheduled": int(schedule["blocks"]),
            "attempt_records": len(group),
            "valid_reports": sum(row["report_valid"] for row in group),
            "incomplete_reports": sum(not row["report_valid"] for row in group),
            "barrier_passes": sum(row["barrier_passed"] for row in group),
            "barrier_timeouts": sum(row["barrier_timeout"] for row in group),
            "header_observations": sum(row["leader_headers_observed"] for row in group),
            "first_chunk_wait_timeouts": sum(row["barrier_timeout"] and "first body chunk" in row["timeout_reason"] for row in group),
            "header_wait_timeouts": sum(row["barrier_timeout"] and "response headers" in row["timeout_reason"] for row in group),
            "other_timeouts": sum(row["barrier_timeout"] and "first body chunk" not in row["timeout_reason"] and "response headers" not in row["timeout_reason"] for row in group),
            "late_response_chunks_after_timeout": sum(row["response_chunk_after_timeout"] for row in group),
            "origin_first_chunk_events": sum(row["origin_first_chunk_event"] for row in group),
            "origin_request_events": sum(row["origin_request_received"] for row in group),
            "late_response_chunk_delay_ms": {
                "n": len(late),
                "min": round(min(late), 3) if late else None,
                "median": round(statistics.median(late), 3) if late else None,
                "max": round(max(late), 3) if late else None,
            },
        })
        if len(group) != int(schedule["blocks"]):
            errors.append(f"{key}: expected {schedule['blocks']} attempts, found {len(group)}")

    root.mkdir(parents=True, exist_ok=True)
    tsv = root / "phase17-attempt-results.tsv"
    columns = list(rows[0]) if rows else []
    with tsv.open("w") as handle:
        handle.write("\t".join(columns) + "\n")
        for row in rows:
            handle.write("\t".join("" if row[column] is None else str(row[column]) for column in columns) + "\n")

    summary = {
        "phase": 17,
        "design": "randomized cyclic-block timeout sensitivity; no-follower T2",
        "source_matrix": schedule,
        "expected_attempts": expected,
        "attempt_rows": len(rows),
        "valid_reports": sum(row["report_valid"] for row in rows),
        "incomplete_reports": sum(not row["report_valid"] for row in rows),
        "barrier_passes": sum(row["barrier_passed"] for row in rows),
        "barrier_timeouts": sum(row["barrier_timeout"] for row in rows),
        "late_response_chunks_after_timeout": sum(row["response_chunk_after_timeout"] for row in rows),
        "cells": cells,
        "integrity_errors": errors,
        "interpretation_limit": (
            "A longer follower_observation deadline changes the runner's client-observation window, "
            "not Varnish configuration. This experiment can establish deadline sensitivity in this "
            "fixture, but cannot establish a Varnish internal mechanism or a universal timeout."
        ),
    }
    (root / "phase17-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    lines = [
        "# Phase 17 — T2 observation-timeout sensitivity",
        "",
        f"Scheduled attempts: **{expected}**; valid reports: **{summary['valid_reports']}**; incomplete reports: **{summary['incomplete_reports']}**.",
        "",
        "| First chunk | Observation deadline | Valid | Incomplete | Header observed | First-chunk wait timeouts | Late stream reads after timeout |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for cell in cells:
        lines.append(
            f"| {cell['size']} | {cell['follower_observation_ms']} ms | {cell['valid_reports']} | "
            f"{cell['incomplete_reports']} | {cell['header_observations']} | {cell['first_chunk_wait_timeouts']} | "
            f"{cell['late_response_chunks_after_timeout']} |"
        )
    lines += [
        "",
        "Incomplete attempts remain in their scheduled denominators. Report validity and barrier completion are separate measures.",
        "",
        "Interpretation is bounded to the pinned Varnish 9.1.0 fixture and this runner's configured observation window. "
        "A timeout-arm effect does not establish internal Varnish buffering, waiter, fetch or stream state.",
        "",
        "Integrity errors: " + (", ".join(errors) if errors else "none") + ".",
        "",
    ]
    (root / "phase17-summary.md").write_text("\n".join(lines))
    print(json.dumps({
        "expected_attempts": expected,
        "attempt_rows": len(rows),
        "valid_reports": summary["valid_reports"],
        "incomplete_reports": summary["incomplete_reports"],
        "barrier_passes": summary["barrier_passes"],
        "barrier_timeouts": summary["barrier_timeouts"],
        "integrity_errors": errors,
    }, indent=2))
    return 2 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
