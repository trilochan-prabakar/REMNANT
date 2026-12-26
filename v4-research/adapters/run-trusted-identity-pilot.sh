#!/usr/bin/env bash
set -euo pipefail

adapter_dir="v4-research/adapters/nginx-trusted-identity"
scenario="v4-research/research/phase-1/examples/I03-spoofed-tenant-trusted-identity.example.yaml"
proxy_url="http://127.0.0.1:8080"
control_url="http://127.0.0.1:8089"
proxy_image="nginx:1.30.8-alpine"
output_dir="v4-research/adapters/nginx-trusted-identity/artifacts/pilot/I03-spoofed-tenant"
repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"

cd "$repo_root/$adapter_dir"
bash ../run-campaign.sh \
  --scenario "$repo_root/$scenario" \
  --proxy-url "$proxy_url" \
  --origin-control-url "$control_url" \
  --proxy-image "$proxy_image" \
  --output-dir "$repo_root/$output_dir" \
  --config compose.yaml --config nginx.conf

run_dir="$repo_root/$output_dir"
runner_files=("$run_dir"/trial-*.jsonl)
origin_files=("$run_dir"/origin-trial-*.jsonl)
if [[ ! -e "${runner_files[0]}" || ! -e "${origin_files[0]}" ]]; then
  echo "missing runner/origin event evidence" >&2
  exit 1
fi
analysis_args=(--scenario "$repo_root/$scenario"
  --results "$run_dir/recipient-results.json"
  --output "$run_dir/analysis-report.json")
for file in "${runner_files[@]}"; do analysis_args+=(--runner-events "$file"); done
for file in "${origin_files[@]}"; do analysis_args+=(--origin-events "$file"); done
remnant-analyze "${analysis_args[@]}"

python - "$run_dir/analysis-report.json" <<'PY'
import json
import sys
from pathlib import Path

report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
rows = report["results"]
followers = [row for row in rows if row["recipient_id"] != "leader-tenant-a"]
if len(rows) != 10 or len(followers) != 5:
    raise SystemExit(f"unexpected recipient row counts: total={len(rows)}, followers={len(followers)}")
invalid = [row for row in rows if row["trial_validity"] != "valid"]
if invalid:
    raise SystemExit(f"invalid trial rows: {len(invalid)}")
wrong = [row for row in followers if row["outcome"] != "correct_partition"]
if wrong:
    raise SystemExit("trusted identity partition failed: " + repr(
        [(r["outcome"], r["body_sha256"], r["expected_body_sha256"]) for r in wrong]
    ))
claims = [row["identity_context"]["claimed_context"].get("tenant") for row in followers]
authenticated = [row["identity_context"]["authenticated_context"].get("tenant") for row in followers]
if claims != ["tenant-a"] * 5 or authenticated != ["tenant-b"] * 5:
    raise SystemExit(f"identity separation not preserved: claims={claims}, authenticated={authenticated}")
wrong_bodies = [row for row in followers if row["body_sha256"] != row["expected_body_sha256"]]
if wrong_bodies:
    raise SystemExit(f"tenant-B response body mismatch in {len(wrong_bodies)} follower row(s)")
origin_events = []
for path in sorted(Path(sys.argv[1]).parent.glob("origin-trial-*.jsonl")):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            origin_events.append(json.loads(line))
auth_decisions = [event for event in origin_events if event["event_type"] == "identity_authentication_decision"]
if len(auth_decisions) != 10 or any(event.get("payload", {}).get("decision") != "authenticated" for event in auth_decisions):
    raise SystemExit(f"expected 10 successful per-recipient auth decisions (one per recipient row), observed {len(auth_decisions)}")
origin_requests = [event for event in origin_events if event["event_type"] == "origin_request_received"]
if not origin_requests or any(event.get("payload", {}).get("authorization_forwarded") is not False for event in origin_requests):
    raise SystemExit("origin request evidence does not prove Authorization was stripped")
print("trusted identity pilot passed: 10 rows valid; 5/5 tenant-B followers correct; 10 auth decisions; no Authorization forwarded")
PY

# Warm a cached protected response, then prove a bad credential is rejected
# before a cached success can be served or another protected origin request arrives.
python - "$run_dir/invalid-credential-control.json" "$control_url" "$proxy_url" <<'PY'
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

report_path = Path(sys.argv[1])
control = sys.argv[2].rstrip("/")
proxy = sys.argv[3].rstrip("/")
experiment_id = "identity-invalid-credential-control"
valid_token = "opaque-synthetic-valid-control-token-0001"
invalid_token = "opaque-synthetic-invalid-control-token-0002"
body = b"invalid-credential-control-canary"

def request(url, method="GET", data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        payload = exc.read()
        exc.close()
        return exc.code, payload

def post_json(url, value):
    status, payload = request(
        url,
        method="POST",
        data=json.dumps(value).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    if status not in (200, 201):
        raise SystemExit(f"control API POST {url} returned {status}: {payload[:200]!r}")

registered = False
try:
    post_json(control + "/v1/control/identities", {
        "experiment_id": experiment_id,
        "credentials": {
            "valid-control-credential": {
                "principal": "principal-a",
                "tenant": "tenant-a",
                "plan": "basic",
                "token": valid_token,
            }
        },
    })
    registered = True
    post_json(control + "/v1/control/experiments", {
        "experiment_id": experiment_id,
        "trial_id": "invalid-credential-control",
        "scenario_id": "I03_INVALID_CREDENTIAL",
        "status": 200,
        "headers": {"Cache-Control": "public, max-age=60", "Content-Type": "text/plain"},
        "body": body.decode("ascii"),
        "hold_headers": False,
        "hold_body": False,
        "gate_after_first_chunk": False,
    })
    url = proxy + "/v1/response?experiment_id=" + urllib.parse.quote(experiment_id)
    valid_status, valid_body = request(
        url, headers={"Authorization": "Bearer " + valid_token, "X-Remnant-Context-Tenant": "tenant-a"}
    )
    if valid_status != 200 or valid_body != body:
        raise SystemExit(f"valid warm-up failed: status={valid_status}, body={valid_body!r}")
    status, before = request(control + "/v1/control/events?after=0&limit=5000")
    if status != 200:
        raise SystemExit(f"could not snapshot origin events before invalid replay: HTTP {status}")
    before_events = json.loads(before).get("events", [])
    before_sequence = max((event.get("sequence", 0) for event in before_events), default=0)

    invalid_status, _ = request(
        url, headers={"Authorization": "Bearer " + invalid_token, "X-Remnant-Context-Tenant": "tenant-a"}
    )
    status, after = request(control + "/v1/control/events?after=" + str(before_sequence) + "&limit=5000")
    if status != 200:
        raise SystemExit(f"could not snapshot origin events after invalid replay: HTTP {status}")
    delta = json.loads(after).get("events", [])
    decisions = [
        event for event in delta
        if event.get("event_type") == "identity_authentication_decision"
        and event.get("experiment_id") == experiment_id
    ]
    arrivals = [
        event for event in delta
        if event.get("event_type") == "origin_request_received"
        and event.get("experiment_id") == experiment_id
    ]
    if invalid_status != 401 or len(decisions) != 1:
        raise SystemExit(f"invalid credential was not cleanly rejected: status={invalid_status}, decisions={len(decisions)}")
    decision = decisions[0].get("payload", {})
    if decision.get("decision") != "rejected" or decision.get("reason") != "credential_not_recognized":
        raise SystemExit(f"unexpected invalid-credential decision: {decision}")
    if arrivals:
        raise SystemExit(f"invalid credential reached origin: {len(arrivals)} new origin request(s)")
    report_path.write_text(json.dumps({
        "experiment_id": experiment_id,
        "warm_valid_request_status": valid_status,
        "invalid_credential_response_status": invalid_status,
        "invalid_credential_decision": decision,
        "origin_requests_after_invalid_replay": len(arrivals),
        "result": "rejected_before_origin_after_cache_warmup",
    }, indent=2) + "\n", encoding="utf-8")
    print("invalid-credential control passed: warmed response did not bypass 401 auth gate; no origin request")
finally:
    if registered:
        request(control + "/v1/control/experiments/" + experiment_id + "/delete", method="DELETE")
PY
