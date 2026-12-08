from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
import uuid

PROXY = os.environ.get("REMNANT_PROXY_URL", "http://127.0.0.1:3128")
CONTROL = os.environ.get("REMNANT_ORIGIN_CONTROL_URL", "http://127.0.0.1:8099")


def request(url: str, method: str = "GET", payload: dict | None = None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, dict(response.headers.items()), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers.items()), error.read()


def header(headers: dict, name: str):
    return next((value for key, value in headers.items() if key.lower() == name.lower()), None)


def wait_ready():
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            if request(f"{PROXY}/healthz")[0] == 200:
                return
        except (OSError, TimeoutError):
            pass
        time.sleep(0.5)
    raise RuntimeError("Squid lab did not become ready")


def main():
    wait_ready()
    experiment = "smoke-" + uuid.uuid4().hex[:16]
    config = {
        "experiment_id": experiment,
        "trial_id": "smoke-trial-1",
        "scenario_id": "SQUID_SMOKE",
        "status": 200,
        "headers": {"Cache-Control": "no-store", "Content-Type": "text/plain"},
        "body": "REMNANT-SQUID-SMOKE-OK\n",
    }
    status, _, _ = request(f"{CONTROL}/v1/control/experiments", "POST", config)
    if status != 201:
        raise AssertionError(f"origin experiment creation failed: HTTP {status}")
    try:
        status, headers, body = request(f"{PROXY}/v1/response?experiment_id={experiment}")
        assert status == 200, status
        assert body == b"REMNANT-SQUID-SMOKE-OK\n", body
        assert header(headers, "X-Remnant-Proxy") == "squid", headers
        print(json.dumps({
            "status": "passed",
            "proxy": "squid",
            "experiment_id": experiment,
            "origin_request_id_present": header(headers, "X-Remnant-Origin-Request") is not None,
            "claim_boundary": "route smoke test only; no collapsed-follower attachment claim",
        }, sort_keys=True))
    finally:
        request(f"{CONTROL}/v1/control/experiments/{experiment}/delete", "DELETE")


if __name__ == "__main__":
    main()
