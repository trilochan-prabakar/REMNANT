#!/usr/bin/env python3
"""Create an attempt-level runner/origin/TCP metadata reconciliation.

Packet timestamps are used only to assign observations to a bounded attempt
window. The capture host clock is not independently calibrated against the
runner/origin process clocks, so sub-millisecond cross-source deltas are
reported as exploratory metadata and must not be interpreted causally.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from datetime import datetime
from pathlib import Path

SCENARIOS = {
    "8k": "E10-T2-follower-matrix-none-8k",
    "16k": "V12-no-follower-t2-first-chunk-16k",
    "24k": "V12-no-follower-t2-first-chunk-24k",
    "32k": "V12-no-follower-t2-first-chunk-32k",
}
END_EVENTS = {"trial_aborted", "failure_cleanup_completed", "trial_completed"}


def utc_epoch(value: str | None) -> float | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def read_events(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def first_event(events: list[dict], event_type: str) -> dict | None:
    return next((event for event in events if event.get("event_type") == event_type), None)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True, help="Extracted Phase 14 artifact directory")
    parser.add_argument("--out", type=Path, required=True, help="Directory for reconciliation outputs")
    parser.add_argument("--blocks", type=int, default=30)
    args = parser.parse_args()
    root, out = args.root, args.out
    packet_path = root / "tcp-packets.tsv"
    if not packet_path.is_file() or packet_path.stat().st_size == 0:
        raise SystemExit("tcp-packets.tsv is missing or empty")

    with packet_path.open(newline="") as handle:
        packets = list(csv.DictReader(handle, delimiter="\t"))
    for packet in packets:
        packet["_epoch"] = float(packet.get("frame.time_epoch") or 0)
        packet["_src"] = int(packet.get("tcp.srcport") or 0)
        packet["_dst"] = int(packet.get("tcp.dstport") or 0)
        packet["_len"] = int(packet.get("tcp.len") or 0)

    rows: list[dict] = []
    errors: list[str] = []
    for block in range(1, args.blocks + 1):
        for size, folder_name in SCENARIOS.items():
            folder = root / f"attempt-{block}" / folder_name
            runner_files = sorted(folder.glob("trial-*.jsonl"))
            origin_files = sorted(folder.glob("origin-trial-*.jsonl"))
            report_path = folder / "analysis-report.json"
            if not runner_files:
                errors.append(f"{block}/{size}: runner event file missing")
                continue
            runner = read_events(runner_files[0])
            origin = read_events(origin_files[0]) if origin_files else []
            start = first_event(runner, "trial_started")
            if not start:
                errors.append(f"{block}/{size}: trial_started event missing")
                continue
            end = next((event for event in reversed(runner) if event.get("event_type") in END_EVENTS), None)
            lo = utc_epoch(start.get("occurred_at_utc"))
            hi = utc_epoch(end.get("occurred_at_utc")) if end else (lo + 20 if lo is not None else None)
            if lo is None or hi is None:
                errors.append(f"{block}/{size}: attempt UTC bounds missing")
                continue
            window = [packet for packet in packets if lo <= packet["_epoch"] <= hi and packet["_len"] > 0]
            by_source = {
                port: [packet for packet in window if packet["_src"] == port]
                for port in (8088, 80, 8084)
            }
            report_valid = False
            if report_path.exists():
                report = json.loads(report_path.read_text())
                validity = report.get("summary", {}).get("trial_validity", {})
                report_valid = int(validity.get("valid", 0)) == 1 and len(report.get("results", [])) == 1
            failed = first_event(runner, "schedule_observation_failed") is not None
            origin_first = next((event for event in origin if event.get("event_type") == "origin_chunk_sent" and event.get("payload", {}).get("chunk_index") == 0), None)
            response_chunk = first_event(runner, "response_chunk_observed")
            leader_first = first_event(runner, "leader_first_chunk_observed")
            cancelled = first_event(origin, "origin_request_cancelled") is not None
            failure_event = first_event(runner, "schedule_observation_failed")
            failure_time = utc_epoch(failure_event.get("occurred_at_utc")) if failure_event else None
            response_chunk_time = utc_epoch(response_chunk.get("occurred_at_utc")) if response_chunk else None
            origin_time = utc_epoch(origin_first.get("occurred_at_utc")) if origin_first else None
            row = {
                "block": block,
                "size": size,
                "scenario": folder_name,
                "trial_id": start.get("trial_id"),
                "valid_report": report_valid,
                "barrier_timeout": failed,
                "response_chunk_observed": response_chunk is not None,
                "leader_first_chunk_observed": leader_first is not None,
                "origin_first_chunk_flush_observed": origin_first is not None,
                "origin_cancel_observed": cancelled,
                "attempt_packet_rows": len(window),
                "backend_8088_payload_packets": len(by_source[8088]),
                "container_80_payload_packets": len(by_source[80]),
                "published_8084_payload_packets": len(by_source[8084]),
                "backend_8088_payload_seen": bool(by_source[8088]),
                "container_80_payload_seen": bool(by_source[80]),
                "published_8084_payload_seen": bool(by_source[8084]),
                "origin_chunk_utc": origin_first.get("occurred_at_utc") if origin_first else "",
                "runner_chunk_utc": response_chunk.get("occurred_at_utc") if response_chunk else "",
                "leader_first_chunk_utc": leader_first.get("occurred_at_utc") if leader_first else "",
                "schedule_failure_utc": failure_event.get("occurred_at_utc") if failure_event else "",
                "first_response_chunk_after_failure_ms": round((response_chunk_time - failure_time) * 1000, 3) if response_chunk_time is not None and failure_time is not None else "",
                "first_backend_packet_epoch": min((packet["_epoch"] for packet in by_source[8088]), default=""),
                "first_container_packet_epoch": min((packet["_epoch"] for packet in by_source[80]), default=""),
                "first_published_packet_epoch": min((packet["_epoch"] for packet in by_source[8084]), default=""),
                "published_packet_minus_origin_ms_exploratory": round((min(packet["_epoch"] for packet in by_source[8084]) - origin_time) * 1000, 3) if by_source[8084] and origin_time is not None else "",
            }
            rows.append(row)

    summaries = {}
    for size in SCENARIOS:
        cell = [row for row in rows if row["size"] == size]
        timeouts = [row for row in cell if row["barrier_timeout"]]
        late_chunk_deltas = [row["first_response_chunk_after_failure_ms"] for row in timeouts if row["first_response_chunk_after_failure_ms"] != ""]
        summaries[size] = {
            "scheduled": args.blocks,
            "attempt_records": len(cell),
            "valid_reports": sum(row["valid_report"] for row in cell),
            "incomplete_reports": sum(not row["valid_report"] for row in cell),
            "barrier_timeouts": len(timeouts),
            "attempts_with_backend_8088_payload": sum(row["backend_8088_payload_seen"] for row in cell),
            "attempts_with_container_80_payload": sum(row["container_80_payload_seen"] for row in cell),
            "attempts_with_published_8084_payload": sum(row["published_8084_payload_seen"] for row in cell),
            "timeouts_with_published_8084_payload": sum(row["published_8084_payload_seen"] for row in timeouts),
            "timeouts_with_response_chunk_event": sum(row["response_chunk_observed"] for row in timeouts),
            "timeouts_with_leader_first_chunk_event": sum(row["leader_first_chunk_observed"] for row in timeouts),
            "late_response_chunk_after_timeout_ms": {
                "count": len(late_chunk_deltas),
                "min": min(late_chunk_deltas) if late_chunk_deltas else None,
                "median": round(statistics.median(late_chunk_deltas), 3) if late_chunk_deltas else None,
                "max": max(late_chunk_deltas) if late_chunk_deltas else None,
            },
        }
        if len(cell) != args.blocks:
            errors.append(f"{size}: expected {args.blocks} attempt records, found {len(cell)}")

    out.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else []
    with (out / "phase16-attempt-tcp-reconciliation.tsv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    result = {
        "phase": 16,
        "input": "Phase 14 extracted artifact",
        "expected_attempts": args.blocks * len(SCENARIOS),
        "packet_metadata_rows": len(packets),
        "capture_host_clock_calibrated_to_process_clocks": False,
        "cross_source_packet_time_deltas": "exploratory only; not suitable for sub-millisecond causal interpretation",
        "port_roles": {"8088": "origin/backend-facing capture tuple", "80": "Varnish container-side response tuple", "8084": "published Varnish listener/client-facing response tuple"},
        "sizes": summaries,
        "integrity_errors": errors,
    }
    (out / "phase16-attempt-tcp-summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 2 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
