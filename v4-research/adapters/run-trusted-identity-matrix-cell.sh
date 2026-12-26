#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "usage: $0 SCENARIO_YAML OUTPUT_DIR" >&2
  exit 2
fi
scenario="$(realpath "$1")"
output_dir="$(realpath -m "$2")"
repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
adapter_dir="$repo_root/v4-research/adapters/nginx-trusted-identity"
mkdir -p "$output_dir"

(cd "$adapter_dir" && bash ../run-campaign.sh \
  --scenario "$scenario" \
  --proxy-url http://127.0.0.1:8080 \
  --origin-control-url http://127.0.0.1:8089 \
  --proxy-image nginx:1.30.8-alpine \
  --output-dir "$output_dir" \
  --config compose.yaml --config nginx.conf)

runner_files=("$output_dir"/trial-*.jsonl)
origin_files=("$output_dir"/origin-trial-*.jsonl)
if [[ ! -e "${runner_files[0]}" || ! -e "${origin_files[0]}" ]]; then
  echo "missing runner/origin evidence for $(basename "$scenario")" >&2
  exit 1
fi
analysis_args=(--scenario "$scenario" --results "$output_dir/recipient-results.json" --output "$output_dir/analysis-report.json")
for file in "${runner_files[@]}"; do analysis_args+=(--runner-events "$file"); done
for file in "${origin_files[@]}"; do analysis_args+=(--origin-events "$file"); done
remnant-analyze "${analysis_args[@]}"

python - "$scenario" "$output_dir" <<'PY'
import json, sys
from pathlib import Path
import yaml

scenario = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))
out = Path(sys.argv[2])
report = json.loads((out / "analysis-report.json").read_text(encoding="utf-8"))
rows = report["results"]
repetitions = scenario["repetitions"]
followers_per_trial = len(scenario["cohort"]["followers"])
expected_rows = repetitions * len(scenario["phase_plan"]) * (1 + followers_per_trial)
expected_followers = repetitions * len(scenario["phase_plan"]) * followers_per_trial
if len(rows) != expected_rows:
    raise SystemExit(f"recipient count mismatch: expected={expected_rows}, actual={len(rows)}")
followers = [r for r in rows if r["recipient_id"] != scenario["cohort"]["leader"]["recipient_id"]]
if len(followers) != expected_followers:
    raise SystemExit(f"follower count mismatch: expected={expected_followers}, actual={len(followers)}")
invalid = [r for r in rows if r["trial_validity"] != "valid"]
if invalid:
    raise SystemExit(f"invalid recipient rows: {len(invalid)}")
if any(r["body_sha256"] != r["expected_body_sha256"] for r in rows):
    raise SystemExit("one or more recipient bodies differ from the deterministic oracle")
expected = {
    "I01_HONEST_SAME_TENANT": ("tenant-a", "basic", "tenant-a", "basic"),
    "I02_HONEST_CROSS_TENANT": ("tenant-b", "basic", "tenant-b", "basic"),
    "I03_SPOOFED_TENANT": ("tenant-b", "basic", "tenant-a", "basic"),
    "I04_SPOOFED_PLAN": ("tenant-a", "premium", "tenant-a", "basic"),
}
sid = scenario["scenario_id"]
if sid not in expected:
    raise SystemExit(f"unexpected trusted-identity matrix scenario: {sid}")
auth_tenant, auth_plan, claim_tenant, claim_plan = expected[sid]
for row in followers:
    ctx = row["identity_context"]
    authenticated, claimed = ctx["authenticated_context"], ctx["claimed_context"]
    if (authenticated.get("tenant"), authenticated.get("plan")) != (auth_tenant, auth_plan):
        raise SystemExit(f"authenticated context mismatch: {authenticated}")
    if (claimed.get("tenant"), claimed.get("plan")) != (claim_tenant, claim_plan):
        raise SystemExit(f"claimed context mismatch: {claimed}")
    if row["dimensions"]["representation"] != "pass":
        raise SystemExit(f"representation mismatch for {sid}: {row['body_sha256']} != {row['expected_body_sha256']}")
    if sid == "I01_HONEST_SAME_TENANT":
        if row["dimensions"]["application"] != "pass" or row["outcome"] not in ("correct_reuse", "correct_fallback"):
            raise SystemExit(f"same-tenant sharing/fallback was not correct: {row['outcome']} / {row['dimensions']}")
    else:
        if row["dimensions"]["application"] != "fail" or row["outcome"] != "correct_partition":
            raise SystemExit(f"expected safe partition for {sid}, got {row['outcome']} / {row['dimensions']}")
events = []
for path in sorted(out.glob("origin-trial-*.jsonl")):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip(): events.append(json.loads(line))
decisions = [e for e in events if e.get("event_type") == "identity_authentication_decision"]
if len(decisions) != expected_rows or any(e.get("payload", {}).get("decision") != "authenticated" for e in decisions):
    raise SystemExit(f"expected {expected_rows} successful auth decisions; observed {len(decisions)}")
requests = [e for e in events if e.get("event_type") == "origin_request_received"]
if not requests or any(e.get("payload", {}).get("authorization_forwarded") is not False for e in requests):
    raise SystemExit("origin evidence does not establish Authorization stripping")
print(f"{sid}: {expected_rows}/{expected_rows} valid rows; {expected_followers}/{expected_followers} followers match authenticated context and oracle; {expected_rows} auth decisions; Authorization stripped")
PY
