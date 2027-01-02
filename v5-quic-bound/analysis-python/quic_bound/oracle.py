"""Fail-closed request-level tenant isolation oracle.

Input is normalized JSONL. Missing or contradictory evidence is INCONCLUSIVE;
absence of a wrong-tenant observation is never enough to claim SAFE.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

OUTCOMES = {"SAFE", "UNSAFE", "INCONCLUSIVE"}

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

def classify_request(request_id: str, events: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [e for e in events if e.get("request_id") == request_id or e.get("experiment_id") == request_id]
    if not rows:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "no evidence for request"}
    types = [e.get("event_type", e.get("type")) for e in rows]
    if any(e.get("contradictory") is True for e in rows) or "evidence_conflict" in types:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "explicitly contradictory evidence"}

    def matching(kind: str) -> list[dict[str, Any]]:
        return [e for e in rows if e.get("event_type", e.get("type")) == kind]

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
    routed = r.get("selected_tenant")
    received = b.get("tenant")
    returned = s.get("tenant")
    if not routed or not received or not returned:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "tenant identity absent from route/backend/response"}
    if received != routed or returned != received:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "route, backend, and response identities disagree"}
    if received != expected:
        return {"request_id": request_id, "outcome": "UNSAFE", "reason": "independent backend receipt proves wrong-tenant delivery", "expected_tenant": expected, "actual_tenant": received}
    if len(reuse) != 1 or len(wire) != 1:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "explicit browser reuse and independent decrypted wire evidence are both required"}
    session = reuse[0].get("connection_id")
    wire_conn = wire[0].get("connection_id")
    stream_id = wire[0].get("stream_id")
    if not session or not wire_conn or session != wire_conn or stream_id is None:
        return {"request_id": request_id, "outcome": "INCONCLUSIVE", "reason": "browser/wire connection linkage or HTTP/3 stream ID missing"}
    return {"request_id": request_id, "outcome": "SAFE", "reason": "verified same-connection HTTP/3 request reached expected tenant backend", "expected_tenant": expected, "actual_tenant": received, "connection_id": session, "stream_id": stream_id}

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
    return 1 if any(r["outcome"] == "UNSAFE" for r in results) else 0

if __name__ == "__main__":
    raise SystemExit(main())
