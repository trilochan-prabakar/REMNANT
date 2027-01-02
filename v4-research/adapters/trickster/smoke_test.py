from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
import uuid

CONTROL = os.environ.get("REMNANT_ORIGIN_CONTROL_URL", "http://127.0.0.1:8189")
PROXIES = {
    "basic": os.environ.get("REMNANT_TRICKSTER_BASIC_URL", "http://127.0.0.1:8480"),
    "progressive": os.environ.get("REMNANT_TRICKSTER_PROGRESSIVE_URL", "http://127.0.0.1:8482"),
}


def request(url: str, method: str = "GET", payload: dict | None = None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, dict(response.headers.items()), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers.items()), error.read()


def header(headers: dict, name: str):
    return next((value for key, value in headers.items() if key.lower() == name.lower()), None)


def wait_ready():
    deadline = time.monotonic() + 90
    pending = set(PROXIES)
    while pending and time.monotonic() < deadline:
        for mode in tuple(pending):
            try:
                status, _, _ = request(f"{PROXIES[mode]}/healthz")
                if status == 200:
                    pending.remove(mode)
            except (OSError, TimeoutError):
                pass
        if pending:
            time.sleep(0.5)
    if pending:
        raise RuntimeError(f"Trickster listeners not ready: {sorted(pending)}")


def main():
    wait_ready()
    results = []
    for mode, proxy in PROXIES.items():
        experiment = f"smoke-{mode}-" + uuid.uuid4().hex[:12]
        config = {
            "experiment_id": experiment,
            "trial_id": f"smoke-{mode}",
            "scenario_id": "TRICKSTER_SMOKE",
            "status": 200,
            "headers": {"Cache-Control": "no-store", "Content-Type": "text/plain"},
            "body": f"REMNANT-TRICKSTER-{mode.upper()}-SMOKE-OK\n",
        }
        status, _, _ = request(f"{CONTROL}/v1/control/experiments", "POST", config)
        if status != 201:
            raise AssertionError(f"{mode}: origin experiment creation failed: HTTP {status}")
        try:
            status, headers, body = request(f"{proxy}/v1/response?experiment_id={experiment}")
            expected = f"REMNANT-TRICKSTER-{mode.upper()}-SMOKE-OK\n".encode()
            assert status == 200, (mode, status)
            assert body == expected, (mode, body)
            marker = header(headers, "X-Remnant-Proxy")
            assert marker == f"trickster-{mode}", (mode, marker, headers)
            results.append({
                "mode": mode,
                "status": "passed",
                "body_bytes": len(body),
                "claim_boundary": "route smoke test only; no collapsed-follower attachment claim",
            })
        finally:
            request(f"{CONTROL}/v1/control/experiments/{experiment}/delete", "DELETE")
    print(json.dumps({"status": "passed", "proxy": "trickster", "results": results}, sort_keys=True))


if __name__ == "__main__":
    main()
