from __future__ import annotations
import json, os, time, urllib.error, urllib.request, uuid

PROXY = os.environ.get("REMNANT_PROXY_URL", "http://127.0.0.1:8080")
CONTROL = os.environ.get("REMNANT_ORIGIN_CONTROL_URL", "http://127.0.0.1:8089")

def request(url: str, method: str = "GET", payload: dict | None = None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            return response.status, dict(response.headers.items()), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers.items()), error.read()

def header(headers: dict, name: str):
    return next((value for key, value in headers.items() if key.lower() == name.lower()), None)

def wait_ready():
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        try:
            if request(f"{PROXY}/healthz")[0] == 200:
                return
        except (OSError, TimeoutError):
            pass
        time.sleep(0.25)
    raise RuntimeError("NGINX lab did not become ready")

def main():
    wait_ready()
    experiment = "smoke-" + uuid.uuid4().hex[:16]
    config = {
        "experiment_id": experiment, "trial_id": "smoke-trial-1",
        "scenario_id": "NGINX_SMOKE", "status": 200,
        "headers": {"Cache-Control": "no-store", "Content-Type": "text/plain"},
        "body": "REMNANT-NGINX-SMOKE-OK\n",
    }
    status, _, _ = request(f"{CONTROL}/v1/control/experiments", "POST", config)
    if status != 201:
        raise AssertionError(f"origin experiment creation failed: HTTP {status}")
    try:
        status, headers, body = request(f"{PROXY}/v1/response?experiment_id={experiment}")
        assert status == 200, status
        assert body == b"REMNANT-NGINX-SMOKE-OK\n", body
        assert header(headers, "X-Remnant-Proxy") == "nginx", headers
        assert header(headers, "X-Remnant-Cache") in {"MISS", "BYPASS", "EXPIRED", "REVALIDATED"}, headers
        print(json.dumps({
            "status": "passed", "proxy": "nginx", "experiment_id": experiment,
            "cache_status": header(headers, "X-Remnant-Cache"),
            "origin_request_id_present": header(headers, "X-Remnant-Origin-Request") is not None,
            "claim_boundary": "route smoke test only; no follower attachment/coalescing claim",
        }, sort_keys=True))
    finally:
        request(f"{CONTROL}/v1/control/experiments/{experiment}/delete", "DELETE")

if __name__ == "__main__":
    main()
