"""Negative control: launch a separate Chromium process for each HTTP/3 origin.

This prevents the browser process from reusing a QUIC session across the two
origins. Packet evidence must show two distinct client UDP tuples.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8443)
    parser.add_argument("--output", type=Path, default=Path("out/browser-fresh.jsonl"))
    parser.add_argument("--keylog-a", type=Path, default=Path("out/fresh-a-keylog.txt"))
    parser.add_argument("--keylog-b", type=Path, default=Path("out/fresh-b-keylog.txt"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    records = []
    with sync_playwright() as p:
        for tenant, keylog in (("tenant-a", args.keylog_a), ("tenant-b", args.keylog_b)):
            browser = p.chromium.launch(headless=True, args=[
                "--enable-quic",
                f"--origin-to-force-quic-on={tenant}.lab.test:{args.port}",
                "--host-resolver-rules=MAP tenant-a.lab.test 127.0.0.1, MAP tenant-b.lab.test 127.0.0.1",
                f"--ssl-key-log-file={keylog.resolve()}",
            ])
            try:
                context = browser.new_context(ignore_https_errors=False)
                page = context.new_page()
                cdp = context.new_cdp_session(page)
                cdp.send("Network.enable")
                pending, responses = {}, {}
                cdp.on("Network.requestWillBeSent", lambda e: pending.__setitem__(e["requestId"], e["request"]["url"]))
                cdp.on("Network.responseReceived", lambda e: responses.__setitem__(e["requestId"], e["response"]))
                exp = f"QBT-FRESH-{tenant.upper()}-0001"
                url = f"https://{tenant}.lab.test:{args.port}/probe?qb_id={exp}"
                body = page.evaluate("""async (target) => { const response = await fetch(target, {cache: 'no-store'}); if (!response.ok) throw new Error("HTTP " + response.status); return await response.json(); }""", url)
                page.wait_for_timeout(100)
                cdp_response = next((v for k,v in responses.items() if pending.get(k, "").startswith(url)), None)
                if cdp_response is None or body.get("experiment_id") != exp:
                    raise RuntimeError(f"fresh control response evidence missing for {exp}")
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
                    "fresh_process_control": True,
                })
                records.append({"type":"response_identity_observed","experiment_id":exp,"tenant":body.get("tenant")})
                context.close()
            finally:
                browser.close()
    args.output.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in records), encoding="utf-8")
    print(json.dumps({"fresh_control_requests":2,"protocols":[r["protocol"] for r in records if r["type"]=="browser_request"]}, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
