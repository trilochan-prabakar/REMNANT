#!/usr/bin/env python3
"""Audit heterogeneous Trickster PCF registration against recipient/origin evidence."""
from __future__ import annotations
import argparse
import collections
import datetime as dt
import json
import shlex
from pathlib import Path
import yaml


def timestamp(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def parse_proxy_log(path: Path) -> list[dict]:
    events = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if "remnant_pcf_observation" not in raw:
            continue
        fields = {}
        for token in shlex.split(raw.split("|", 1)[-1].strip()):
            if "=" in token:
                key, value = token.split("=", 1)
                fields[key] = value
        if fields.get("event") == "remnant_pcf_observation":
            fields["_line"] = line_no
            if fields.get("time"):
                fields["_time"] = timestamp(fields["time"])
            events.append(fields)
    return events


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def fail(message: str) -> None:
    raise SystemExit(message)


def artifact_cell_name(scenario_path: Path) -> str:
    """Map scenario filenames to the stable workflow artifact directory."""
    name = scenario_path.name
    for suffix in (".example.yaml", ".yaml"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
            break
    return name.removesuffix("-large-first-chunk")


def verify_scenario(cell: Path, scenario_path: Path, proxy_events: list[dict]) -> dict:
    scenario = yaml.safe_load(scenario_path.read_text(encoding="utf-8"))
    report_path = cell / "analysis-report.json"
    if not report_path.is_file():
        execution_path = cell / "schedule-execution.json"
        execution = json.loads(execution_path.read_text(encoding="utf-8")) if execution_path.is_file() else {}
        failures = []
        for event_file in sorted(cell.glob("trial-*.jsonl")):
            for event in jsonl(event_file):
                if event.get("event_type") == "schedule_observation_failed":
                    failures.append(event.get("payload", {}).get("reason", "unspecified schedule observation failure"))
        reason = "; ".join(dict.fromkeys(failures)) or "no recipient analysis report was produced"
        fail(
            f"{scenario['scenario_id']}: incomplete schedule evidence; "
            f"runner_exit_code={execution.get('runner_exit_code', 'unknown')}; {reason}"
        )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    summary = report["summary"]
    cohort = scenario["cohort"]
    leader = cohort["leader"]
    followers = cohort["followers"]
    recipients = [leader, *followers]
    recipient_ids = {r["recipient_id"] for r in recipients}
    expected = {
        r["recipient_id"]: ("correct_reuse" if
            r.get("request_context", {}).get("tenant") == leader.get("request_context", {}).get("tenant")
            else "correct_partition")
        for r in followers
    }
    if summary["recipient_results"] != 15 or summary["trial_validity"].get("valid", 0) != 15:
        fail(f"{scenario['scenario_id']}: expected 15 valid recipient rows; got {summary}")
    by_trial = collections.defaultdict(dict)
    for row in report["results"]:
        by_trial[(row["repetition"], row["phase"])][row["recipient_id"]] = row
    if len(by_trial) != 5:
        fail(f"{scenario['scenario_id']}: expected five T2 trial reports, got {len(by_trial)}")
    trial_summaries = []
    direct_count = 0
    for repetition in range(1, 6):
        trial_id = f"trial-{repetition:04d}-T2"
        runner_path = cell / f"{trial_id}-T2.jsonl"
        origin_path = cell / f"origin-{trial_id}-T2.jsonl"
        if not runner_path.is_file() or not origin_path.is_file():
            fail(f"{scenario['scenario_id']}/{trial_id}: missing complete runner/origin JSONL")
        runner, origin = jsonl(runner_path), jsonl(origin_path)
        rows = by_trial.get((repetition, "T2"), {})
        if set(rows) != recipient_ids:
            fail(f"{trial_id}: recipient set mismatch: {sorted(rows)}")
        for recipient_id, outcome in expected.items():
            if rows[recipient_id]["outcome"] != outcome or rows[recipient_id]["completion"] != "complete":
                fail(f"{trial_id}: {recipient_id} expected {outcome}/complete, got {rows[recipient_id]}")
        if rows[leader["recipient_id"]]["outcome"] != "inconclusive":
            fail(f"{trial_id}: leader must remain a baseline/inconclusive row")
        for rid, row in rows.items():
            if row["completion"] != "complete" or row.get("status_code") != 200 or not row.get("body_bytes"):
                fail(f"{trial_id}: {rid} did not deliver a complete HTTP 200 body")
            if row.get("body_sha256") != row.get("expected_body_sha256"):
                fail(f"{trial_id}: {rid} body digest differs from its scenario-defined representation")

        barrier = next((e for e in runner if e["event_type"] == "t2_client_first_chunk_barrier_observed"), None)
        if not barrier or barrier.get("payload", {}).get("client_first_chunk_visibility_required") is not True:
            fail(f"{trial_id}: missing client-observed T2 first-chunk barrier")
        dispatches = {e.get("recipient_id"): e for e in runner if e["event_type"] == "request_dispatched"}
        headers = {e.get("recipient_id"): e for e in runner if e["event_type"] == "response_headers_observed"}
        if set(dispatches) != recipient_ids or set(headers) != recipient_ids:
            fail(f"{trial_id}: missing recipient dispatch/header observation")
        if any(e["sequence"] <= barrier["sequence"] for rid, e in dispatches.items() if rid != leader["recipient_id"]):
            fail(f"{trial_id}: a follower was dispatched before the T2 barrier")
        transition = next((e for e in runner if e["event_type"] == "phase_transition"
                           and e.get("payload", {}).get("action") == "later_chunks_released"), None)
        if not transition:
            fail(f"{trial_id}: missing later-chunk release transition")
        if any(headers[rid]["sequence"] >= transition["sequence"] for rid in recipient_ids if rid != leader["recipient_id"]):
            fail(f"{trial_id}: follower headers were not observed before later chunks were released")
        release_events = [e for e in origin if e["event_type"] == "chunk_gate_released"]
        if len(release_events) < 1:
            fail(f"{trial_id}: origin evidence has no chunk_gate_released event")
        first_release = min(timestamp(e["occurred_at_utc"]) for e in release_events)
        origin_by_runner_request = {
            e.get("payload", {}).get("runner_request_id"): e
            for e in origin if e["event_type"] == "origin_request_received"
            and e.get("payload", {}).get("runner_request_id")
        }

        experiment_ids = {e.get("experiment_id") for e in runner if e.get("experiment_id")}
        if len(experiment_ids) != 1:
            fail(f"{trial_id}: runner events do not identify exactly one experiment")
        experiment_id = next(iter(experiment_ids))
        trial_proxy = [e for e in proxy_events if e.get("remnant_experiment_id") == experiment_id]
        dispatch_ids = {rid: e.get("request_id") for rid, e in dispatches.items()}
        if any(not value for value in dispatch_ids.values()):
            fail(f"{trial_id}: missing runner request IDs")
        leader_request = dispatch_ids[leader["recipient_id"]]
        sessions = [e for e in trial_proxy if e.get("remnant_event") == "pcf_session_created"
                    and e.get("remnant_request_id") == leader_request]
        if len(sessions) != 1:
            fail(f"{trial_id}: expected one leader PCF session event, got {len(sessions)}")
        session = sessions[0]
        leader_origin = origin_by_runner_request.get(leader_request)
        if not leader_origin or rows[leader["recipient_id"]].get("origin_response_id") != leader_origin.get("request_id"):
            fail(f"{trial_id}: leader origin request cannot be cross-correlated")
        leader_regs = [e for e in trial_proxy if e.get("remnant_event") == "pcf_client_registered"
                       and e.get("remnant_request_id") == leader_request
                       and e.get("remnant_recipient_id") == leader["recipient_id"]]
        if len(leader_regs) != 1 or leader_regs[0].get("remnant_flight_id_hash") != session.get("remnant_flight_id_hash"):
            fail(f"{trial_id}: leader AddClient registration missing or flight hash mismatch")
        copies = [e for e in trial_proxy if e.get("remnant_event") == "pcf_session_copy_finished"
                  and e.get("remnant_request_id") == leader_request]
        if len(copies) != 1 or copies[0].get("copy_failed") != "false":
            fail(f"{trial_id}: leader PCF copy did not finish cleanly")

        follower_evidence = {}
        for follower in followers:
            rid = follower["recipient_id"]
            request_id = dispatch_ids[rid]
            registrations = [e for e in trial_proxy if e.get("remnant_event") == "pcf_client_registered"
                             and e.get("remnant_request_id") == request_id
                             and e.get("remnant_recipient_id") == rid]
            shared = [e for e in registrations if e.get("remnant_flight_id_hash") == session.get("remnant_flight_id_hash")]
            eligible = expected[rid] == "correct_reuse"
            origin_event = origin_by_runner_request.get(request_id)
            origin_id = rows[rid].get("origin_response_id")
            if eligible:
                if origin_event is not None or origin_id != rows[leader["recipient_id"]].get("origin_response_id"):
                    fail(f"{trial_id}: eligible follower {rid} unexpectedly used an independent origin request")
                if len(shared) != 1 or not str(shared[0].get("remnant_role", "")).startswith("follower"):
                    fail(f"{trial_id}: eligible follower {rid} lacks exactly one direct registration with leader flight")
            else:
                if origin_event is None or origin_id != origin_event.get("request_id"):
                    fail(f"{trial_id}: ineligible follower {rid} lacks a distinct correlated origin request")
                if origin_id == rows[leader["recipient_id"]].get("origin_response_id"):
                    fail(f"{trial_id}: ineligible follower {rid} reused the leader origin response")
                if shared:
                    fail(f"{trial_id}: ineligible follower {rid} registered with leader flight")
            if len(registrations) > 1:
                fail(f"{trial_id}: duplicate AddClient registrations for {rid}: {len(registrations)}")
            for event in registrations:
                if "_time" not in event or event["_time"] >= first_release:
                    fail(f"{trial_id}: {rid} registration was not before the first origin chunk-gate release")
                if event["_time"] < timestamp(dispatches[rid]["occurred_at_utc"]):
                    fail(f"{trial_id}: {rid} registration predates runner dispatch")
            direct_count += len(registrations)
            follower_evidence[rid] = {
                "expected_oracle_outcome": expected[rid],
                "registration_events": len(registrations),
                "registered_with_leader_flight": bool(shared),
                "registration_flight_hashes": sorted(e.get("remnant_flight_id_hash", "") for e in registrations),
            }
        trial_summaries.append({
            "trial_id": trial_id,
            "leader_flight_hash": session.get("remnant_flight_id_hash"),
            "followers": follower_evidence,
            "all_recorded_registrations_before_first_gate_release": True,
        })
    expected_counts = collections.Counter(["inconclusive"] + list(expected.values()))
    observed_counts = collections.Counter(summary["outcomes"])
    for outcome, count in expected_counts.items():
        if observed_counts[outcome] != count * 5:
            fail(f"{scenario['scenario_id']}: expected {count*5} {outcome} rows, got {observed_counts[outcome]}")
    return {
        "scenario_id": scenario["scenario_id"],
        "valid_trials": 5,
        "recipient_rows": 15,
        "expected_follower_outcomes": expected,
        "direct_follower_registration_events": direct_count,
        "trials": trial_summaries,
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--artifact-root", required=True, type=Path)
    p.add_argument("--proxy-log", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--scenario", action="append", required=True, type=Path)
    args = p.parse_args()
    events = parse_proxy_log(args.proxy_log)
    counts = collections.Counter(e.get("remnant_event") for e in events)
    cells = []
    for scenario_path in args.scenario:
        # Workflow cell labels intentionally omit the diagnostic fixture suffix.
        # Resolve that stable label explicitly instead of looking beside the scenario filename.
        cell_name = artifact_cell_name(scenario_path)
        cell = args.artifact_root / cell_name
        if not cell.is_dir():
            fail(f"{scenario_path.name}: artifact cell directory not found: {cell}")
        cells.append(verify_scenario(cell, scenario_path, events))
    result = {
        "schema_version": "1.0.0",
        "direct_proxy_events": dict(counts),
        "cells": cells,
        "claim_boundary": (
            "Each pcf_client_registered event is observed inside the pinned ProgressiveCollapseForwarder.AddClient "
            "call site immediately after its active-client counter increments. Matching flight hashes establish "
            "same-session registration; registration does not prove complete stream delivery. Ineligible recipients "
            "are only shown not to have registered with the leader's observed flight in these captured runs."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"verified {len(cells)} heterogeneous cells and {sum(c['direct_follower_registration_events'] for c in cells)} direct follower registration events")


if __name__ == "__main__":
    main()
