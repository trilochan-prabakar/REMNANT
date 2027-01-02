"""Fail-closed request-level tenant isolation oracle.

Input is normalized JSONL. Missing or contradictory evidence is INCONCLUSIVE;
absence of a wrong-tenant observation is never enough to claim SAFE.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

def load_events(paths: list[Path]) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for path in paths:
        with path.open("r", encoding="utf-8") as stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    value = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
                if not isinstance(value, dict):
                    raise ValueError(f"{path}:{line_no}: event must be an object")
                events.append(value)
    return events

def kind(event: dict[str, Any]) -> str | None:
    return event.get("event_type", event.get("type"))

def classify_request(request_id: str, events: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [e for e in events if e.get("request_id") == request_id or e.get("experiment_id") == request_id]
    if not rows:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "no evidence for request"}
    types = [kind(e) for e in rows]
    if any(e.get("contradictory") is True for e in rows) or "evidence_conflict" in types:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "explicitly contradictory evidence"}

    def matching(event_type: str) -> list[dict[str, Any]]:
        return [e for e in rows if kind(e) == event_type]

    browser = matching("browser_request")
    reuse = matching("browser_existing_session_reuse")
    wire = matching("wire_http3_request")
    route = matching("gateway_route_selected")
    backend = matching("backend_request_received")
    response = matching("response_identity_observed")
    if len(browser) != 1:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "browser request evidence missing or duplicated"}
    expected = browser[0].get("expected_tenant")
    authority = browser[0].get("authority")
    if not expected or not authority:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "expected tenant or authority missing"}
    if len(route) != 1 or len(backend) != 1 or len(response) != 1:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "route, backend receipt, or response identity evidence missing or duplicated"}
    r, b, s = route[0], backend[0], response[0]
    routed, received, returned = r.get("selected_tenant"), b.get("tenant"), s.get("tenant")
    if not routed or not received or not returned:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "tenant identity absent from route/backend/response"}
    if received != routed or returned != received:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "route, backend, and response identities disagree"}
    if len(reuse) != 1 or len(wire) != 1:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "explicit browser reuse and independent decrypted wire evidence are both required"}
    reuse_event, wire_event = reuse[0], wire[0]
    browser_connection = browser[0].get("connection_id")
    if not browser_connection or browser_connection in {"None", ""} or reuse_event.get("connection_id") != browser_connection:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "browser existing-session event does not match CDP connection ID"}
    if wire_event.get("authority", "").lower() != authority.lower() or wire_event.get("stream_id") is None:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "decrypted wire authority or stream evidence missing"}
    if str(browser[0].get("remote_ip")) != str(wire_event.get("remote_ip")) or str(browser[0].get("remote_port")) != str(wire_event.get("remote_port")):
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "browser and packet endpoint evidence does not correlate"}
    wire_connection = wire_event.get("connection_id")
    wire_pair = [e for e in events if kind(e) == "wire_http3_request" and e.get("connection_id") == wire_connection]
    if not wire_connection or len({e.get("experiment_id") for e in wire_pair}) < 2 or len({e.get("stream_id") for e in wire_pair}) < 2:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "wire evidence does not prove two distinct HTTP/3 streams on one QUIC path"}
    prior_id = reuse_event.get("prior_experiment_id")
    prior_browser = [e for e in events if kind(e) == "browser_request" and e.get("experiment_id") == prior_id]
    prior_wire = [e for e in wire_pair if e.get("experiment_id") == prior_id]
    if len(prior_browser) != 1 or len(prior_wire) != 1 or prior_browser[0].get("connection_id") != browser_connection:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "prior-origin browser and wire observations do not corroborate reuse"}
    if r.get("authority", "").lower() != authority.lower() or r.get("expected_tenant") != expected:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "gateway route does not match browser authority and expected tenant"}
    client_endpoint = f"{wire_event.get('client_ip')}:{wire_event.get('client_port')}"
    gateway_connections = [e for e in events if kind(e) == "gateway_connection_opened" and e.get("remote_addr") == client_endpoint]
    if len(gateway_connections) != 1:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "gateway connection cannot be independently linked to captured client endpoint"}
    gateway_connection_id = gateway_connections[0].get("connection_instance_id")
    prior_routes = [e for e in events if kind(e) == "gateway_route_selected" and e.get("experiment_id") == prior_id]
    if not gateway_connection_id or r.get("connection_instance_id") != gateway_connection_id or len(prior_routes) != 1 or prior_routes[0].get("connection_instance_id") != gateway_connection_id:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "gateway connection and both origin route events do not corroborate one connection"}
    if received != expected:
        return {"request_id": request_id, "outcome": "UNSAFE", "reason": "verified cross-origin HTTP/3 reuse reached an unintended tenant backend", "expected_tenant": expected, "actual_tenant": received, "browser_connection_id": browser_connection, "wire_connection_id": wire_connection, "gateway_connection_id": gateway_connection_id, "stream_id": wire_event["stream_id"]}
    return {"request_id": request_id, "outcome": "SAFE", "reason": "verified cross-origin HTTP/3 reuse reached expected tenant backend", "expected_tenant": expected, "actual_tenant": received, "browser_connection_id": browser_connection, "wire_connection_id": wire_connection, "stream_id": wire_event["stream_id"]}

def classify_all(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ids = sorted({str(e.get("request_id") or e.get("experiment_id")) for e in events if e.get("request_id") or e.get("experiment_id")})
    return [classify_request(i, events) for i in ids]

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events", nargs="+", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    results = classify_all(load_events(args.events))
    rendered = "".join(json.dumps(r, sort_keys=True) + "\n" for r in results)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    # Security outcomes are data, not process failures. Campaign policy decides\n    # whether an observed UNSAFE result is expected (fault injection) or fatal.\n    return 0

if __name__ == "__main__":
    raise SystemExit(main())
