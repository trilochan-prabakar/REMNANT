#!/usr/bin/env bash
set -euo pipefail

adapter_dir="v5/adapters/nginx-trusted-identity"
scenario="v5/research/phase-1/examples/I03-spoofed-tenant-trusted-identity.example.yaml"
proxy_url="http://127.0.0.1:8080"
control_url="http://127.0.0.1:8089"
proxy_image="nginx:1.30.8-alpine"
output_dir="v5/adapters/nginx-trusted-identity/artifacts/pilot/I03-spoofed-tenant"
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
print("trusted identity pilot passed: 5/5 forged tenant claims ignored; 5/5 correct partitions; tenant-B body digests verified")
PY
