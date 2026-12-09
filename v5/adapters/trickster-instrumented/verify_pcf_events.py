#!/usr/bin/env python3
"""Verify direct Trickster PCF AddClient observations against runner/origin events."""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import re
import shlex
from pathlib import Path


def parse_time(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def parse_log(path: Path) -> list[dict]:
    events = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if "remnant_pcf_observation" not in raw:
            continue
        payload = raw.split("|", 1)[-1].strip()
        fields = {}
        for token in shlex.split(payload):
            if "=" in token:
                key, value = token.split("=", 1)
                fields[key] = value
        if fields.get("event") != "remnant_pcf_observation":
            continue
        fields["_line"] = line_no
        fields["_raw"] = raw
        if "time" in fields:
            fields["_time"] = parse_time(fields["time"])
        events.append(fields)
    return events


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def verify_cell(output: Path, phase: str, proxy_events: list[dict]) -> dict:
    report = json.loads((output / "analysis-report.json").read_text(encoding="utf-8"))
    summary = report["summary"]
    if summary["recipient_results"] != 15 or summary["trial_validity"].get("valid", 0) != 15:
        raise SystemExit(f"{phase}: expected 15 valid recipient rows, got {summary}")
    if summary["outcomes"].get("correct_reuse", 0) != 10 or summary["outcomes"].get("inconclusive", 0) != 5:
        raise SystemExit(f"{phase}: expected 10 correct follower reuses and 5 inconclusive leaders, got {summary['outcomes']}")
    registered_total = 0
    trial_summaries = []
    for runner_path in sorted(output.glob(f"trial-*-{phase}-{phase}.jsonl")):
        origin_path = output / runner_path.name.replace("trial-", "origin-trial-", 1)
        runner = read_jsonl(runner_path)
        origin = read_jsonl(origin_path)
        trial_id = runner_path.stem
        configured = next((e for e in origin if e["event_type"] == "experiment_configured"), None)
        if not configured:
            raise SystemExit(f"{trial_id}: missing experiment_configured origin event")
        experiment_id = configured["experiment_id"]
        release_type = "body_gate_released" if phase == "T1" else "chunk_gate_released"
        release = next((e for e in origin if e["event_type"] == release_type), None)
        if not release:
            raise SystemExit(f"{trial_id}: missing {release_type}")
        release_time = parse_time(release["occurred_at_utc"])

        dispatches = {
            e["recipient_id"]: e["request_id"]
            for e in runner if e["event_type"] == "request_dispatched"
        }
        origin_requests = [e for e in origin if e["event_type"] == "origin_request_received"]
        if len(origin_requests) != 1:
            raise SystemExit(f"{trial_id}: expected exactly one origin request, got {len(origin_requests)}")
        leader_request = origin_requests[0].get("payload", {}).get("runner_request_id")
        if not leader_request:
            raise SystemExit(f"{trial_id}: origin request is missing runner request correlation")
        trial_events = [
            e for e in proxy_events
            if e.get("remnant_experiment_id") == experiment_id
        ]
        candidates = [
            e for e in trial_events
            if e.get("remnant_event") == "pcf_candidate_evaluated"
        ]
        if len(candidates) != 1:
            raise SystemExit(f"{trial_id}: expected one PCF eligibility evaluation, got {len(candidates)}")
        candidate = candidates[0]
        if candidate.get("size_eligible") != "true" or candidate.get("response_eligible") != "true":
            raise SystemExit(
                f"{trial_id}: PCF candidate was not eligible: "
                f"size={candidate.get('size_eligible')} response={candidate.get('response_eligible')}"
            )
        sessions = [
            e for e in trial_events
            if e.get("remnant_event") == "pcf_session_created"
            and e.get("remnant_role") == "leader"
        ]
        if len(sessions) != 1:
            candidates = [e for e in trial_events if e.get("remnant_event") in {
                "pcf_candidate_evaluated", "pcf_session_not_created"
            }]
            raise SystemExit(
                f"{trial_id}: expected exactly one PCF session-created event, got {len(sessions)}; "
                f"candidate diagnostics={[(e.get('remnant_event'), e.get('response_eligible'), e.get('size_eligible')) for e in candidates]}"
            )
        session = sessions[0]
        if session.get("remnant_request_id") != leader_request:
            raise SystemExit(f"{trial_id}: PCF leader request ID does not match origin leader request")
        leader_registrations = [
            e for e in trial_events
            if e.get("remnant_event") == "pcf_client_registered"
            and e.get("remnant_role") == "leader"
            and e.get("remnant_request_id") == leader_request
        ]
        if len(leader_registrations) != 1:
            raise SystemExit(f"{trial_id}: expected one leader PCF client registration, got {len(leader_registrations)}")
        if leader_registrations[0].get("remnant_flight_id_hash") != session.get("remnant_flight_id_hash"):
            raise SystemExit(f"{trial_id}: leader registration flight hash mismatch")
        copy_finished = [
            e for e in trial_events
            if e.get("remnant_event") == "pcf_session_copy_finished"
            and e.get("remnant_role") == "leader"
        ]
        if len(copy_finished) != 1 or copy_finished[0].get("copy_failed") != "false":
            raise SystemExit(f"{trial_id}: PCF upstream copy did not finish cleanly: {copy_finished}")

        attached = []
        for recipient in ("follower-01", "follower-02"):
            request_id = dispatches.get(recipient)
            if not request_id:
                raise SystemExit(f"{trial_id}: missing runner dispatch for {recipient}")
            matches = [
                e for e in trial_events
                if e.get("remnant_event") == "pcf_client_registered"
                and e.get("remnant_recipient_id") == recipient
                and e.get("remnant_request_id") == request_id
                and str(e.get("remnant_role", "")).startswith("follower")
            ]
            if len(matches) != 1:
                raise SystemExit(
                    f"{trial_id}: expected one direct AddClient registration event for {recipient}/{request_id}, got {len(matches)}"
                )
            event = matches[0]
            if event.get("remnant_flight_id_hash") != session.get("remnant_flight_id_hash"):
                raise SystemExit(f"{trial_id}: follower {recipient} attached to a different PCF flight hash")
            if "_time" not in event or event["_time"] >= release_time:
                raise SystemExit(
                    f"{trial_id}: {recipient} AddClient event was not observed before {release_type}"
                )
            if event["_line"] <= session["_line"]:
                raise SystemExit(f"{trial_id}: follower attachment log preceded PCF session creation")
            attached.append(recipient)
        registered_total += len(attached)
        trial_summaries.append({
            "trial_id": trial_id,
            "experiment_id": experiment_id,
            "phase": phase,
            "flight_id_hash": session.get("remnant_flight_id_hash"),
            "registered_followers": attached,
            "all_registered_before_gate_release": True,
        })
    if len(trial_summaries) != 5:
        raise SystemExit(f"{output}: expected 5 {phase} trials, found {len(trial_summaries)}")
    return {"phase": phase, "trials": trial_summaries, "direct_follower_registrations": registered_total}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-root", required=True, type=Path)
    parser.add_argument("--proxy-log", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    proxy_events = parse_log(args.proxy_log)
    counts = collections.Counter(e.get("remnant_event") for e in proxy_events)
    summaries = [
        verify_cell(args.artifact_root / "t1", "T1", proxy_events),
        verify_cell(args.artifact_root / "t2", "T2", proxy_events),
    ]
    result = {
        "schema_version": "1.0.0",
        "direct_proxy_events": dict(counts),
        "cells": summaries,
        "claim": (
            "Each reported follower registration is observed inside ProgressiveCollapseForwarder.AddClient "
            "immediately after its active-client count increments, and occurred before the relevant origin gate release. "
            "Registration does not by itself prove successful stream completion."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"verified {sum(s['direct_follower_registrations'] for s in summaries)} direct follower PCF registrations")


if __name__ == "__main__":
    main()
