#!/usr/bin/env python3
"""Reconcile Phase 14 Varnish T2 packet metadata with runner/origin events.

The workflow generates this TSV with an unprivileged tshark process after
transferring the temporary capture to the runner account.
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


def utc_epoch(value: str) -> float:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def read_events(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--blocks", type=int, default=30)
    args = parser.parse_args()
    root = args.root
    packet_path = root / "tcp-packets.tsv"
    packets = []
    if packet_path.exists():
        with packet_path.open(newline="") as handle:
            packets = list(csv.DictReader(handle, delimiter="\t"))

    for packet in packets:
        packet["_epoch"] = float(packet.get("frame.time_epoch") or 0)
        packet["_src"] = int(packet.get("tcp.srcport") or 0)
        packet["_dst"] = int(packet.get("tcp.dstport") or 0)
        packet["_len"] = int(packet.get("tcp.len") or 0)
        packet["_retrans"] = bool(packet.get("tcp.analysis.retransmission"))

    summary = {
        "phase": 14,
        "expected_blocks": args.blocks,
        "expected_attempts": args.blocks * len(SCENARIOS),
        "packet_metadata_rows": len(packets),
        "packet_metadata_columns": list(packets[0].keys()) if packets else [],
        "sizes": {},
        "clock_alignment": {"samples": 0, "min_offset_ms": None, "median_offset_ms": None, "max_offset_ms": None},
        "capture": {"pcap_retained": (root / "host-traffic.pcap").exists(), "metadata_present": packet_path.exists()},
        "integrity_errors": [],
    }
    offsets = []
    for size, folder_name in SCENARIOS.items():
        result = {
            "scheduled": args.blocks, "reports_valid": 0, "incomplete": 0,
            "barrier_timeouts": 0, "runner_body_bytes_observed": 0,
            "origin_first_chunk_flush_events": 0, "origin_cancel_events": 0,
            "attempts_with_backend_payload_observed": 0,
            "attempts_with_client_payload_observed": 0,
            "attempts_with_both_paths_observed": 0,
            "attempts_with_neither_path_observed": 0,
            "backend_payload_segment_observations": 0,
            "client_payload_segment_observations": 0,
            "tcp_retransmission_observations": 0,
        }
        for block in range(1, args.blocks + 1):
            folder = root / f"attempt-{block}" / folder_name
            runner_files = sorted(folder.glob("trial-*.jsonl"))
            origin_files = sorted(folder.glob("origin-trial-*.jsonl"))
            report = folder / "analysis-report.json"
            if report.exists():
                data = json.loads(report.read_text())
                validity = data.get("summary", {}).get("trial_validity", {})
                if int(validity.get("valid", 0)) == 1 and len(data.get("results", [])) == 1:
                    result["reports_valid"] += 1
                else:
                    result["incomplete"] += 1
            else:
                result["incomplete"] += 1
            if not runner_files:
                continue
            runner = read_events(runner_files[0])
            origin = read_events(origin_files[0]) if origin_files else []
            dispatched = next((e for e in runner if e.get("event_type") == "request_dispatched"), None)
            received = next((e for e in origin if e.get("event_type") == "origin_request_received"), None)
            if dispatched and received:
                offsets.append((utc_epoch(received["occurred_at_utc"]) - utc_epoch(dispatched["occurred_at_utc"])) * 1000)
            failed = any(e.get("event_type") == "schedule_observation_failed" for e in runner)
            result["barrier_timeouts"] += int(failed)
            result["runner_body_bytes_observed"] += int(any(
                e.get("event_type") == "response_chunk_observed" for e in runner
            ))
            result["origin_first_chunk_flush_events"] += sum(
                e.get("event_type") == "origin_chunk_sent" and e.get("payload", {}).get("chunk_index") == 0
                for e in origin
            )
            result["origin_cancel_events"] += sum(e.get("event_type") == "origin_request_cancelled" for e in origin)
            start = next((e for e in runner if e.get("event_type") == "trial_started"), None)
            end = next((e for e in reversed(runner) if e.get("event_type") in {"trial_aborted", "failure_cleanup_completed", "trial_completed"}), None)
            if not start:
                continue
            lo = utc_epoch(start["occurred_at_utc"])
            hi = utc_epoch(end["occurred_at_utc"]) if end else lo + 20
            window = [p for p in packets if lo <= p["_epoch"] <= hi]
            backend = [p for p in window if p["_src"] == 8088 and p["_len"] > 0]
            client = [p for p in window if p["_src"] in {80, 8084} and p["_len"] > 0]
            result["backend_payload_segment_observations"] += len(backend)
            result["client_payload_segment_observations"] += len(client)
            result["tcp_retransmission_observations"] += sum(p["_retrans"] for p in window)
            has_backend, has_client = bool(backend), bool(client)
            result["attempts_with_backend_payload_observed"] += int(has_backend)
            result["attempts_with_client_payload_observed"] += int(has_client)
            result["attempts_with_both_paths_observed"] += int(has_backend and has_client)
            result["attempts_with_neither_path_observed"] += int(not has_backend and not has_client)
        summary["sizes"][size] = result

    if offsets:
        summary["clock_alignment"] = {
            "samples": len(offsets),
            "min_offset_ms": round(min(offsets), 3),
            "median_offset_ms": round(statistics.median(offsets), 3),
            "max_offset_ms": round(max(offsets), 3),
        }
    if not packets:
        summary["integrity_errors"].append("TCP packet metadata is missing or empty")
    if summary["capture"]["pcap_retained"]:
        summary["integrity_errors"].append("Raw PCAP must not be retained in the artifact")
    for size, data in summary["sizes"].items():
        if data["reports_valid"] + data["incomplete"] != args.blocks:
            summary["integrity_errors"].append(f"{size}: attempt reconciliation does not equal {args.blocks}")
    if summary["clock_alignment"]["samples"] == 0:
        summary["integrity_errors"].append("No runner/origin UTC clock-alignment samples were available")

    (root / "phase14-summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    lines = [
        "# Phase 14 — synchronized Varnish T2 TCP delivery trace", "",
        f"Scheduled attempts: **{summary['expected_attempts']}**; packet metadata rows: **{len(packets)}**.", "",
        "| First chunk | Valid reports | Incomplete | Barrier timeouts | Backend payload observed | Client payload observed | Both paths observed |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for size, data in summary["sizes"].items():
        lines.append(f"| {size} | {data['reports_valid']} | {data['incomplete']} | {data['barrier_timeouts']} | {data['attempts_with_backend_payload_observed']} | {data['attempts_with_client_payload_observed']} | {data['attempts_with_both_paths_observed']} |")
    clock = summary["clock_alignment"]
    lines += ["", f"UTC dispatch-to-origin-receive offset: n={clock['samples']}, min={clock['min_offset_ms']} ms, median={clock['median_offset_ms']} ms, max={clock['max_offset_ms']} ms.", "",
              "Packet observations are not unique wire-packet counts: capture on the any interface may observe packets at multiple interfaces. A payload segment observed on the backend or client path does not prove Varnish internal state. No raw PCAP or packet payload is retained.", "",
              "Integrity errors: " + (", ".join(summary["integrity_errors"]) if summary["integrity_errors"] else "none") + ".", ""]
    (root / "phase14-summary.md").write_text("\n".join(lines))
    print("\n".join(lines))
    return 2 if summary["integrity_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
