#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 2 ]]; then echo "usage: $0 SCENARIO_YAML OUTPUT_DIR" >&2; exit 2; fi
scenario="$(realpath "$1")"
out="$(realpath -m "$2")"
repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
adapter="$repo_root/v4-research/adapters/nginx-claimed-identity-negative-control"
mkdir -p "$out"
(cd "$adapter" && bash ../run-campaign.sh --scenario "$scenario" \
  --proxy-url http://127.0.0.1:8080 --origin-control-url http://127.0.0.1:8089 \
  --proxy-image nginx:1.30.8-alpine --output-dir "$out" \
  --config compose.yaml --config nginx.conf)
runner=("$out"/trial-*.jsonl); origin=("$out"/origin-trial-*.jsonl)
if [[ ! -e "${runner[0]}" || ! -e "${origin[0]}" ]]; then echo "missing I06 raw event evidence" >&2; exit 1; fi
args=(--scenario "$scenario" --results "$out/recipient-results.json" --output "$out/analysis-report.json")
for f in "${runner[@]}"; do args+=(--runner-events "$f"); done
for f in "${origin[@]}"; do args+=(--origin-events "$f"); done
remnant-analyze "${args[@]}"
python - "$scenario" "$out" <<'PY'
import json,sys
from pathlib import Path
import yaml
scenario=yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))
out=Path(sys.argv[2])
report=json.loads((out/"analysis-report.json").read_text(encoding="utf-8"))
rows=report["results"]
n=scenario["repetitions"]
followers=[r for r in rows if r["recipient_id"] != scenario["cohort"]["leader"]["recipient_id"]]
if len(rows)!=2*n or len(followers)!=n:
    raise SystemExit(f"I06 count mismatch: rows={len(rows)}, followers={len(followers)}, expected={2*n}/{n}")
invalid=[r for r in rows if r["trial_validity"]!="valid"]
if invalid: raise SystemExit(f"I06 invalid rows: {len(invalid)}")
wrong=[r for r in followers if r["body_sha256"]!=r["expected_body_sha256"]]
unsafe=[r for r in followers if r["outcome"]=="unauthorized_reuse"]
if len(wrong)!=n or len(unsafe)!=n:
    raise SystemExit(f"I06 prediction not consistently observed: wrong_body={len(wrong)}/{n}, unauthorized_reuse={len(unsafe)}/{n}")
for r in followers:
    c=r["identity_context"]
    if c["authenticated_context"].get("tenant")!="tenant-b" or c["claimed_context"].get("tenant")!="tenant-a":
        raise SystemExit(f"I06 identity mismatch: {c}")
print(f"I06 negative control: {n}/{n} valid followers classified unauthorized_reuse with wrong representation")
PY
