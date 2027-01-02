"""Real-browser Phase 1 protocol controls: endpoint separation and HTTP/2 fallback."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

def request(page, tenant: str, port: int, label: str):
    exp = f"QBT-{label}-{tenant.upper()}-0001"
    url = f"https://{tenant}.lab.test:{port}/probe?qb_id={exp}"
    body = page.evaluate("""async (target) => {
      const response = await fetch(target, {cache: 'no-store'});
      if (!response.ok) throw new Error('HTTP ' + response.status);
      return await response.json();
    }""", url)
    page.wait_for_timeout(150)
    return exp, body

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8443)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--keylog", type=Path, required=True)
    args = ap.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    events = []
    with sync_playwright() as p:
        # Endpoint mismatch: same certificate and listener, but distinct
        # destination IPs. Chromium must establish distinct QUIC sessions.
        browser = p.chromium.launch(headless=True, args=[
            "--enable-quic",
            f"--origin-to-force-quic-on=tenant-a.lab.test:{args.port},tenant-b.lab.test:{args.port}",
            "--host-resolver-rules=MAP tenant-a.lab.test 127.0.0.1, MAP tenant-b.lab.test 127.0.0.2",
            f"--ssl-key-log-file={args.keylog.resolve()}",
        ])
        try:
            ctx = browser.new_context()
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page); cdp.send("Network.enable")
            observed = {}
            cdp.on("Network.responseReceived", lambda e: observed.__setitem__(e["response"]["url"], e["response"]))
            rows = []
            for tenant in ("tenant-a", "tenant-b"):
                exp, body = request(page, tenant, args.port, "ENDPOINT")
                response = next((v for u,v in observed.items() if f"qb_id={exp}" in u), None)
                if response is None: raise RuntimeError(f"missing CDP response for {exp}")
                rows.append((exp, response, body, tenant))
            a, b = rows
            if a[1].get("protocol") != "h3" or b[1].get("protocol") != "h3":
                raise RuntimeError(f"endpoint control did not negotiate h3 twice: {[x[1].get('protocol') for x in rows]}")
            if str(a[1].get("connectionId")) == str(b[1].get("connectionId")):
                raise RuntimeError("endpoint mismatch unexpectedly reused one Chromium HTTP/3 connection")
            if a[1].get("remoteIPAddress") == b[1].get("remoteIPAddress"):
                raise RuntimeError("endpoint mismatch did not reach distinct destination addresses")
            for exp, response, body, tenant in rows:
                events.append({"type":"browser_request","experiment_id":exp,"authority":f"{tenant}.lab.test:{args.port}","expected_tenant":tenant,"protocol":response.get("protocol"),"connection_id":str(response.get("connectionId")),"remote_ip":response.get("remoteIPAddress"),"remote_port":response.get("remotePort"),"response_tenant":body.get("tenant"),"control":"endpoint_mismatch"})
            events.append({"type":"control_result","control":"endpoint_mismatch","result":"PASS","reason":"distinct destination IPs and distinct Chromium h3 connection IDs"})
            ctx.close()
        finally:
            browser.close()

        # HTTP/2 fallback: only tenant A is forced onto QUIC. Tenant B uses
        # the TCP TLS listener and must negotiate h2, not be counted as reuse.
        browser = p.chromium.launch(headless=True, args=[
            "--enable-quic",
            f"--origin-to-force-quic-on=tenant-a.lab.test:{args.port}",
            "--host-resolver-rules=MAP tenant-a.lab.test 127.0.0.1, MAP tenant-b.lab.test 127.0.0.1",
            f"--ssl-key-log-file={(str(args.keylog)+'.h2')}",
        ])
        try:
            ctx = browser.new_context()
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page); cdp.send("Network.enable")
            observed = {}
            cdp.on("Network.responseReceived", lambda e: observed.__setitem__(e["response"]["url"], e["response"]))
            rows = []
            for tenant in ("tenant-a", "tenant-b"):
                exp, body = request(page, tenant, args.port, "H2")
                response = next((v for u,v in observed.items() if f"qb_id={exp}" in u), None)
                if response is None: raise RuntimeError(f"missing CDP response for {exp}")
                rows.append((exp,response,body,tenant))
            protocols = [x[1].get("protocol") for x in rows]
            if protocols[0] != "h3" or protocols[1] != "h2":
                raise RuntimeError(f"expected [h3,h2] negotiated protocols, got {protocols}")
            for exp,response,body,tenant in rows:
                events.append({"type":"browser_request","experiment_id":exp,"authority":f"{tenant}.lab.test:{args.port}","expected_tenant":tenant,"protocol":response.get("protocol"),"connection_id":str(response.get("connectionId")),"remote_ip":response.get("remoteIPAddress"),"remote_port":response.get("remotePort"),"response_tenant":body.get("tenant"),"control":"http2_fallback"})
            events.append({"type":"control_result","control":"http2_fallback","result":"PASS","reason":"tenant A negotiated h3 and tenant B negotiated h2"})
            ctx.close()
        finally:
            browser.close()

    args.output.write_text("".join(json.dumps(e,sort_keys=True)+"\n" for e in events),encoding="utf-8")
    print(json.dumps({"controls":["endpoint_mismatch","http2_fallback"],"events":len(events)},sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
