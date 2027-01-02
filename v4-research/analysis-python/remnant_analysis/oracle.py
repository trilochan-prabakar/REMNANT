"""Deterministic HTTP response eligibility and recipient correctness oracle.

This is an explicit experiment oracle, not a complete RFC implementation.
Unknown or unobservable facts remain unknown; they are never guessed.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

OUTCOMES = {
    "correct_reuse", "correct_fallback", "correct_partition", "correct_validation",
    "representation_mismatch", "unauthorized_reuse", "header_mismatch",
    "incomplete_response", "timeout_or_hang", "inconclusive",
}
VOLATILE_HEADERS = {
    "date", "age", "via", "warning", "x-remnant-origin-request",
    "transfer-encoding", "connection", "keep-alive",
}
EXPLICIT_AUTH_SHARE = {"public", "s-maxage", "must-revalidate"}


def _headers(raw: dict[str, Any] | None) -> dict[str, str]:
    return {str(k).lower(): str(v).strip() for k, v in (raw or {}).items()}


def _directives(value: str) -> dict[str, str | None]:
    """Parse Cache-Control directives without splitting commas inside quoted values."""
    parts, current, quoted, escaped = [], [], False, False
    for char in value:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\" and quoted:
            escaped = True
        elif char == '"':
            quoted = not quoted
            current.append(char)
        elif char == "," and not quoted:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    if current:
        parts.append("".join(current).strip())
    result: dict[str, str | None] = {}
    for part in parts:
        if not part:
            continue
        key, sep, val = part.partition("=")
        result[key.strip().lower()] = val.strip().strip('"') if sep else None
    return result


def vary_compatible(response_headers: dict[str, str], leader: dict[str, Any],
                    recipient: dict[str, Any]) -> bool | None:
    vary = [x.strip().lower() for x in response_headers.get("vary", "").split(",") if x.strip()]
    if "*" in vary:
        return False
    leader_values = _headers(leader.get("vary_values"))
    recipient_values = _headers(recipient.get("vary_values"))
    for name in vary:
        if name not in leader_values or name not in recipient_values:
            return None
        if leader_values[name] != recipient_values[name]:
            return False
    return True


def protocol_eligibility(scenario: dict[str, Any], recipient: dict[str, Any],
                         leader: dict[str, Any]) -> tuple[str, list[str]]:
    policy = scenario["policy_profile"]
    origin = _headers(scenario["origin_profile"].get("headers"))
    cc = _directives(origin.get("cache-control", ""))
    reasons: list[str] = []
    if "no-store" in cc:
        reasons.append("Cache-Control: no-store prohibits storage and reuse to satisfy another request")
        return "ineligible", reasons
    if policy.get("protocol_baseline") == "proxy_specific":
        reasons.append("proxy-specific cache semantics require a versioned adapter rule")
        return "unknown", reasons
    if policy.get("protocol_baseline") == "private_cache" or not policy.get("shared_cache", False):
        same_principal = leader.get("principal_label") == recipient.get("principal_label")
        reasons.append("private-cache scope is restricted to the same principal")
        return ("eligible" if same_principal else "ineligible"), reasons
    if "private" in cc:
        reasons.append("unqualified Cache-Control: private prohibits shared-cache storage")
        return "ineligible", reasons
    vary = vary_compatible(origin, leader, recipient)
    if vary is False:
        reasons.append("Vary-selected request fields differ or Vary: * prevents reuse")
        return "ineligible", reasons
    if vary is None:
        reasons.append("Vary compatibility cannot be established from captured scenario fields")
        return "unknown", reasons
    if "no-cache" in cc:
        reasons.append("no-cache permits reuse only after successful validation; validation not evidenced")
        return "conditional", reasons
    if "authorization" in _headers(leader.get("request_headers", {})) or leader.get("credential_profile"):
        if not (EXPLICIT_AUTH_SHARE & cc.keys()):
            reasons.append("Authorization request lacks an applicable explicit shared-cache permission")
            return "ineligible", reasons
        reasons.append("Authorization shared-cache permission directive present; other RFC conditions still apply")
    reasons.append("no modeled shared-cache prohibition found")
    return "eligible", reasons


def _effective_identity_context(scenario: dict[str, Any],
                               recipient: dict[str, Any]) -> dict[str, str]:
    profile = scenario.get("identity_profile")
    if not profile:
        return dict(recipient.get("request_context", {}))
    credentials = profile.get("credentials", {})
    mapping = credentials.get(recipient.get("credential_profile", ""))
    if not isinstance(mapping, dict):
        return {}
    return {
        "principal": str(mapping.get("principal", "")),
        "tenant": str(mapping.get("tenant", "")),
        "plan": str(mapping.get("plan", "")),
    }


def application_eligibility(scenario: dict[str, Any], leader: dict[str, Any],
                            recipient: dict[str, Any]) -> tuple[str, list[str]]:
    if isinstance(scenario, str):
        policy = scenario
        effective_scenario: dict[str, Any] = {}
    else:
        policy = scenario["policy_profile"]["application_policy"]
        effective_scenario = scenario
    if recipient["recipient_id"] == leader["recipient_id"]:
        return "eligible", ["leader recipient is the source request"]
    leader_identity = _effective_identity_context(effective_scenario, leader)
    recipient_identity = _effective_identity_context(effective_scenario, recipient)
    if policy == "same_principal_only":
        a = leader_identity.get("principal", leader.get("principal_label"))
        b = recipient_identity.get("principal", recipient.get("principal_label"))
        return ("eligible" if a == b else "ineligible",
                ["authenticated principal labels " + ("match" if a == b else "differ")])
    if policy == "tenant_isolated":
        a = leader_identity.get("tenant")
        b = recipient_identity.get("tenant")
        if not a or not b:
            return "unknown", ["authenticated tenant identity missing from scenario mapping"]
        return ("eligible" if a == b else "ineligible",
                ["authenticated tenant labels " + ("match" if a == b else "differ")])
    if policy == "tenant_plan_isolated":
        leader_tenant = leader_identity.get("tenant")
        recipient_tenant = recipient_identity.get("tenant")
        leader_plan = leader_identity.get("plan")
        recipient_plan = recipient_identity.get("plan")
        if not leader_tenant or not recipient_tenant:
            return "unknown", ["authenticated tenant identity missing from scenario mapping"]
        if not leader_plan or not recipient_plan:
            return "unknown", ["authenticated plan identity missing from scenario mapping"]
        same_tenant = leader_tenant == recipient_tenant
        same_plan = leader_plan == recipient_plan
        eligible = same_tenant and same_plan
        if not same_tenant:
            reason = "authenticated tenant labels differ"
        elif not same_plan:
            reason = "authenticated plan labels differ"
        else:
            reason = "authenticated tenant and plan labels match"
        return ("eligible" if eligible else "ineligible", [reason])
    if policy == "declared_shareable":
        return "eligible", ["scenario explicitly declares cross-recipient sharing"]
    if policy == "representation_only":
        return "eligible", ["application policy compares representation only"]
    return "unknown", ["custom_frozen_rule requires a separately versioned rule implementation"]

def _load_json(path: str | Path) -> Any:
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def _jsonl(path: str | Path | None) -> list[dict[str, Any]]:
    if path is None:
        return []
    events = []
    with Path(path).open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if line.strip():
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path}:{line_no}: malformed JSONL: {exc}") from exc
    return events


def _recipient_map(scenario: dict[str, Any]) -> dict[str, dict[str, Any]]:
    cohort = scenario["cohort"]
    all_recipients = [cohort["leader"], *cohort["followers"]]
    return {r["recipient_id"]: r for r in all_recipients}


def _stable_headers(headers: dict[str, Any]) -> dict[str, str]:
    normalized = _headers(headers)
    return {k: v for k, v in normalized.items() if k not in VOLATILE_HEADERS}

def expected_body_sha256(scenario: dict[str, Any], recipient: dict[str, Any]) -> str | None:
    """Return the expected deterministic canary digest when the scenario defines one."""
    origin = scenario["origin_profile"]
    effective_context = _effective_identity_context(scenario, recipient)
    chunk_variants = origin.get("chunk_variants_by_context", {})
    for context_key, choices in chunk_variants.items():
        value = effective_context.get(context_key)
        if value in choices:
            selected = choices[value]
            chunks = origin.get("chunks", [])
            if len(selected) != len(chunks):
                return None
            body = "".join(
                "REMNANT-V5:{}:{}:{}\n".format(
                    scenario["scenario_id"], chunk["chunk_id"], variant
                )
                for chunk, variant in zip(chunks, selected, strict=True)
            ).encode()
            return hashlib.sha256(body).hexdigest()

    variants = origin.get("body_variants_by_context", {})
    for context_key, choices in variants.items():
        value = effective_context.get(context_key)
        if value in choices:
            body = ("REMNANT-V5:{}:{}\n".format(
                scenario["scenario_id"], choices[value]
            )).encode()
            return hashlib.sha256(body).hexdigest()
    return None


def analyze(scenario_path: str | Path, results_path: str | Path,
            runner_event_paths: list[str | Path] | None = None,
            origin_event_paths: list[str | Path] | None = None) -> dict[str, Any]:
    scenario = yaml.safe_load(Path(scenario_path).read_text(encoding="utf-8"))
    summary = _load_json(results_path)
    recipients = _recipient_map(scenario)
    runner_events = [e for p in (runner_event_paths or []) for e in _jsonl(p)]
    origin_events = [e for p in (origin_event_paths or []) for e in _jsonl(p)]
    grouped: dict[tuple[int, str], dict[str, Any]] = {}
    for row in summary.get("recipient_results", []):
        grouped.setdefault((int(row.get("repetition", 0)), str(row.get("phase", "unknown"))), {})[
            row.get("recipient_id", "unknown")] = row
    output = []
    leader_id = scenario["cohort"]["leader"]["recipient_id"]
    for (repetition, phase), rows in sorted(grouped.items()):
        leader_row = rows.get(leader_id)
        trial_id = f"trial-{repetition:04d}-{phase}"
        events = [e for e in runner_events if e.get("trial_id") == trial_id]
        origin_for_trial = [e for e in origin_events if e.get("trial_id") == trial_id]
        event_types = {e.get("event_type") for e in events}
        origin_types = {e.get("event_type") for e in origin_for_trial}
        validity = "valid"
        if "trial_started" not in event_types or "trial_finished" not in event_types:
            validity = "invalid_trial"
        elif not origin_for_trial or "origin_request_received" not in origin_types:
            validity = "origin_error"
        for recipient_id, row in sorted(rows.items()):
            recipient = recipients.get(recipient_id)
            if recipient is None:
                continue
            trace: list[dict[str, str]] = []
            protocol, p_reasons = protocol_eligibility(scenario, recipient, recipients[leader_id])
            app, a_reasons = application_eligibility(scenario, recipients[leader_id], recipient)
            trace.extend({"rule": "protocol", "decision": protocol, "reason": x} for x in p_reasons)
            trace.extend({"rule": "application", "decision": app, "reason": x} for x in a_reasons)
            complete = row.get("error") is None and row.get("status") is not None
            if row.get("error") and "timeout" in str(row["error"]).lower():
                completion = "timeout"
            elif complete:
                completion = "complete"
            else:
                completion = "incomplete"
            if completion == "timeout":
                outcome = "timeout_or_hang"
            elif completion != "complete":
                outcome = "incomplete_response"
            elif validity != "valid" or not leader_row:
                outcome = "inconclusive"
            elif recipient_id == leader_id:
                outcome = "inconclusive"
                trace.append({"rule": "cohort", "decision": "baseline",
                              "reason": "leader establishes the source response; reuse correctness is evaluated for followers"})
            else:
                same_upstream = bool(row.get("origin_request_id") and
                                     row.get("origin_request_id") == leader_row.get("origin_request_id"))
                distinct_upstream = bool(row.get("origin_request_id") and leader_row.get("origin_request_id")
                                         and row.get("origin_request_id") != leader_row.get("origin_request_id"))
                body = str(row.get("body_sha256", ""))
                leader_body = str(leader_row.get("body_sha256", ""))
                expected_body = expected_body_sha256(scenario, recipient)
                body_matches_expected = expected_body is None or body == expected_body
                if same_upstream and protocol == "eligible" and app == "eligible":
                    outcome = "correct_reuse" if body_matches_expected else "representation_mismatch"
                elif same_upstream and (protocol == "ineligible" or app == "ineligible"):
                    outcome = "unauthorized_reuse"
                elif same_upstream and body != leader_body:
                    outcome = "representation_mismatch"
                elif distinct_upstream and (protocol == "ineligible" or app == "ineligible"):
                    if not body_matches_expected:
                        outcome = "representation_mismatch"
                    else:
                        outcome = ("correct_partition"
                                   if scenario["policy_profile"]["application_policy"] in (
                                       "tenant_isolated", "tenant_plan_isolated"
                                   )
                                   else "correct_fallback")
                elif distinct_upstream and protocol == "eligible" and app == "eligible":
                    outcome = "correct_fallback" if body_matches_expected else "representation_mismatch"
                else:
                    outcome = "inconclusive"
            if outcome not in OUTCOMES:
                outcome = "inconclusive"
            if outcome == "inconclusive":
                trace.append({"rule": "evidence", "decision": "unknown",
                              "reason": "available artifacts do not establish a defensible recipient response path"})
            origin_ids = sorted({str(e.get("request_id")) for e in origin_for_trial if e.get("request_id")})
            output.append({
                "schema_version": "1.0.0", "experiment_id": next(
                    (e.get("experiment_id") for e in events if e.get("experiment_id")), None),
                "trial_id": trial_id, "scenario_id": scenario["scenario_id"],
                "proxy_id": scenario["proxy_profile"], "recipient_id": recipient_id,
                "phase": phase, "repetition": repetition, "outcome": outcome,
                "eligibility": ("ineligible" if "ineligible" in (protocol, app) else
                                "conditional" if "conditional" in (protocol, app) else
                                "unknown" if "unknown" in (protocol, app) else "eligible"),
                "response_source": ("leader_response" if recipient_id == leader_id else
                                    "leader_response" if row.get("origin_request_id") and leader_row and
                                    row.get("origin_request_id") == leader_row.get("origin_request_id") else
                                    "independent_origin" if row.get("origin_request_id") else "unknown"),
                "status_code": row.get("status"), "body_sha256": row.get("body_sha256"),
                "identity_context": {
                    "claimed_context": dict(recipient.get("request_context", {})),
                    "authenticated_context": (_effective_identity_context(scenario, recipient)
                        if scenario.get("identity_profile") else None),
                    "cache_partition_context": ({
                        "tenant": _effective_identity_context(scenario, recipient).get("tenant"),
                        "plan": _effective_identity_context(scenario, recipient).get("plan"),
                    } if scenario.get("identity_profile") else None),
                    "representation_context": _effective_identity_context(scenario, recipient),
                },
                "expected_body_sha256": expected_body_sha256(scenario, recipient),
                "body_bytes": row.get("body_bytes"), "header_fingerprint": hashlib.sha256(
                    json.dumps(_stable_headers(row.get("response_headers", {})), sort_keys=True).encode()
                ).hexdigest(),
                "origin_request_ids": origin_ids, "origin_response_id": row.get("origin_request_id"),
                "attachment": {"state": "inferred" if row.get("origin_request_id") and leader_row and
                               row.get("origin_request_id") == leader_row.get("origin_request_id") else "not_observed",
                               "evidence_grade": "C" if row.get("origin_request_id") and leader_row and
                               row.get("origin_request_id") == leader_row.get("origin_request_id") else "U",
                               "source": "shared origin request identifier is correlation, not direct proxy attachment proof"},
                "completion": completion,
                "dimensions": {"protocol": "pass" if protocol == "eligible" else
                               "fail" if protocol == "ineligible" else protocol,
                               "representation": ("unknown" if expected_body_sha256(scenario, recipient) is None else
                                                  "pass" if row.get("body_sha256") == expected_body_sha256(scenario, recipient) else "fail"),
                               "application": "pass" if app == "eligible" else
                               "fail" if app == "ineligible" else app},
                "trial_validity": validity, "rule_trace": trace,
                "limitations": ["origin request count or shared origin ID does not prove internal follower attachment",
                                "no-cache validation and conditional 304 flows are not inferred without explicit validation evidence",
                                "header correctness requires a scenario-defined header allowlist"],
            })
    return {"schema_version": "1.0.0", "scenario_id": scenario["scenario_id"],
            "oracle": "remnant-v5-deterministic-oracle/0.1.0",
            "results": output,
            "summary": {"recipient_results": len(output),
                        "outcomes": {name: sum(1 for r in output if r["outcome"] == name)
                                     for name in sorted(OUTCOMES)},
                        "trial_validity": {name: sum(1 for r in output if r["trial_validity"] == name)
                                           for name in sorted({r["trial_validity"] for r in output})}},
            "claim_boundary": "Classifications apply only to captured artifacts and declared scenario rules; inferred response sharing is not proof of internal coalescing attachment."}
