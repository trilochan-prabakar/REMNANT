"""Run real Chromium requests and export CDP HTTP/3 connection evidence.

The probe intentionally fails closed: a pair of successful HTTP responses is
not treated as proof of coalescing unless CDP reports h3 for both and the same
connectionId for the two distinct origins.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8443)
    parser.add_argument("--run-label", default="SAFE", choices=["SAFE", "FAULT", "CADDY", "TRAEFIK"])
    parser.add_argument("--output", type=Path, default=Path("out/browser.jsonl"))
    parser.add_argument("--netlog", type=Path, default=Path("out/chromium-netlog.json"))
    parser.add_argument("--keylog", type=Path, default=Path("out/chromium-keylog.txt"))
    parser.add_argument("--allow-no-reuse", action="store_true")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=[
            "--enable-quic",
            f"--origin-to-force-quic-on=tenant-a.lab.test:{args.port},tenant-b.lab.test:{args.port}",
            "--host-resolver-rules=MAP tenant-a.lab.test 127.0.0.1, MAP tenant-b.lab.test 127.0.0.1",
            f"--log-net-log={args.netlog.resolve()}",
            f"--ssl-key-log-file={args.keylog.resolve()}",
            "--net-log-capture-mode=Everything",
        ])
        context = browser.new_context(ignore_https_errors=False)
        page = context.new_page()
        cdp = context.new_cdp_session(page)
        cdp.send("Network.enable")
        pending: dict[str, str] = {}
        responses: dict[str, dict] = {}
        cdp.on("Network.requestWillBeSent", lambda e: pending.__setitem__(e["requestId"], e["request"]["url"]))
        cdp.on("Network.responseReceived", lambda e: responses.__setitem__(e["requestId"], e["response"]))
        for tenant in ("tenant-a", "tenant-b"):
            exp = f"QBT-{args.run_label}-{tenant.upper()}-0001"
            url = f"https://{tenant}.lab.test:{args.port}/probe?qb_id={exp}"
            body = page.evaluate("""async (target) => { const response = await fetch(target, {cache: 'no-store'}); if (!response.ok) throw new Error("HTTP " + response.status); return await response.json(); }""", url)
            if body.get("experiment_id") != exp:
                raise RuntimeError(f"experiment ID mismatch for {tenant}: {body}")
            # Give CDP events a short event-loop turn before inspecting the map.
            page.wait_for_timeout(100)
            cdp_response = next((v for k,v in responses.items() if pending.get(k, "").startswith(url)), None)
            if cdp_response is None:
                raise RuntimeError(f"CDP responseReceived missing for {exp}")
            records.append({
                "type": "browser_request",
                "experiment_id": exp,
                "authority": f"{tenant}.lab.test:{args.port}",
                "expected_tenant": tenant,
                "protocol": cdp_response.get("protocol"),
                "connection_id": str(cdp_response.get("connectionId")) if cdp_response.get("connectionId") is not None else None,
                "remote_ip": cdp_response.get("remoteIPAddress"),
                "remote_port": cdp_response.get("remotePort"),
                "response_tenant": body.get("tenant"),
            })
            records.append({
                "type": "response_identity_observed",
                "experiment_id": exp,
                "tenant": body.get("tenant"),
            })
        first, second = records[0], records[2]
        if first.get("protocol") == "h3" and second.get("protocol") == "h3" and first.get("connection_id") not in (None, "None", "") and first.get("connection_id") == second.get("connection_id"):
            records.append({
                "type": "browser_existing_session_reuse",
                "experiment_id": second["experiment_id"],
                "connection_id": second["connection_id"],
                "prior_experiment_id": first["experiment_id"],
                "basis": "Chromium CDP Network.responseReceived: same h3 connectionId across distinct origins",
            })
        else:
            records.append({
                "type": "browser_reuse_not_proven",
                "experiment_id": second["experiment_id"],
                "first_protocol": first.get("protocol"),
                "second_protocol": second.get("protocol"),
                "first_connection_id": first.get("connection_id"),
                "second_connection_id": second.get("connection_id"),
            })
        context.close()
        browser.close()
    with args.output.open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, sort_keys=True) + "\n")
    print(json.dumps({"requests": 2, "protocols": [records[0].get("protocol"), records[2].get("protocol")], "connection_ids": [records[0].get("connection_id"), records[2].get("connection_id")], "reuse_proven": records[-1].get("type") == "browser_existing_session_reuse"}, sort_keys=True))
    reuse = records[-1].get("type") == "browser_existing_session_reuse"
    valid_h3 = all(records[i].get("protocol") == "h3" and records[i].get("response_tenant") == records[i].get("expected_tenant") for i in (0, 2))
    return 0 if reuse or (args.allow_no_reuse and valid_h3) else 3

if __name__ == "__main__":
    raise SystemExit(main())
