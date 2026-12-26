#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  bash v4-research/adapters/run-pilot-campaign.sh \
    --adapter-dir v4-research/adapters/nginx \
    --proxy-url http://127.0.0.1:8080 \
    --origin-control-url http://127.0.0.1:8089 \
    --proxy-image nginx:1.30.8-alpine \
    --output-root v4-research/adapters/nginx/artifacts/pilot \
    --config compose.yaml --config nginx.conf

The adapter must already be built and running. Run from the repository root.
This executes the five-trial T0 E01-E08 pilot matrix and produces an oracle
report for each scenario. T1/T2 cells run in the progressive-validation workflow. It does not reset cache state or start/stop services.
EOF
}

adapter_dir=""
proxy_url=""
origin_control_url=""
proxy_image=""
output_root=""
configs=()

while (($#)); do
  case "$1" in
    --adapter-dir|--proxy-url|--origin-control-url|--proxy-image|--output-root|--config)
      if (($# < 2)); then
        echo "missing value for $1" >&2
        usage >&2
        exit 2
      fi
      key="$1"
      value="$2"
      shift 2
      case "$key" in
        --adapter-dir) adapter_dir="$value" ;;
        --proxy-url) proxy_url="$value" ;;
        --origin-control-url) origin_control_url="$value" ;;
        --proxy-image) proxy_image="$value" ;;
        --output-root) output_root="$value" ;;
        --config) configs+=("$value") ;;
      esac
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$adapter_dir" || -z "$proxy_url" || -z "$origin_control_url" ||
      -z "$proxy_image" || -z "$output_root" || ${#configs[@]} -eq 0 ]]; then
  usage >&2
  exit 2
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "$script_dir/../.." && pwd)"
adapter_path="$repo_root/$adapter_dir"
output_path="$repo_root/$output_root"

if [[ ! -d "$adapter_path" || ! -f "$adapter_path/compose.yaml" ]]; then
  echo "adapter directory or compose.yaml not found: $adapter_path" >&2
  exit 2
fi
command -v remnant-analyze >/dev/null || {
  echo "remnant-analyze is not installed; run: python -m pip install -e \"$repo_root/v4-research/analysis-python\"" >&2
  exit 127
}

mkdir -p "$output_path"
cd "$adapter_path"

scenarios=(
  "$repo_root/v4-research/research/phase-1/examples/pilot-single-recipient.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/pilot-homogeneous-eligible.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/pilot-mixed-tenant.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E02-private-response.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E03-no-store-response.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E04-vary-match.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E05-vary-mismatch.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E07-auth-no-permission.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E07-auth-public.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E07-auth-s-maxage.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E07-auth-must-revalidate.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E08-omitted-plan-key.example.yaml"
  "$repo_root/v4-research/research/phase-1/examples/E08-plan-vary-control.example.yaml"
)

for scenario in "${scenarios[@]}"; do
  scenario_name="$(basename "$scenario" .example.yaml)"
  run_dir="$output_path/$scenario_name"
  run_args=(
    --scenario "$scenario"
    --proxy-url "$proxy_url"
    --origin-control-url "$origin_control_url"
    --proxy-image "$proxy_image"
    --output-dir "$run_dir"
  )
  for config in "${configs[@]}"; do
    run_args+=(--config "$config")
  done

  bash "$script_dir/run-campaign.sh" "${run_args[@]}"

  runner_files=("$run_dir"/trial-*.jsonl)
  origin_files=("$run_dir"/origin-trial-*.jsonl)
  if [[ ! -e "${runner_files[0]}" || ! -e "${origin_files[0]}" ]]; then
    echo "missing runner/origin event files for $scenario_name" >&2
    exit 1
  fi

  analysis_args=(
    --scenario "$scenario"
    --results "$run_dir/recipient-results.json"
    --output "$run_dir/analysis-report.json"
  )
  for event_file in "${runner_files[@]}"; do
    analysis_args+=(--runner-events "$event_file")
  done
  for event_file in "${origin_files[@]}"; do
    analysis_args+=(--origin-events "$event_file")
  done
  remnant-analyze "${analysis_args[@]}"

  python - "$scenario" "$run_dir/analysis-report.json" <<'PY'
import json
import sys
from pathlib import Path

import yaml

scenario_path, report_path = map(Path, sys.argv[1:])
scenario = yaml.safe_load(scenario_path.read_text(encoding="utf-8"))
report = json.loads(report_path.read_text(encoding="utf-8"))
expected = scenario["repetitions"] * len(scenario["phase_plan"]) * (
    1 + len(scenario["cohort"]["followers"])
)
summary = report["summary"]
if summary["recipient_results"] != expected:
    raise SystemExit(
        f"expected {expected} recipient classifications, got {summary['recipient_results']}"
    )
valid = summary["trial_validity"].get("valid", 0)
if valid != expected:
    raise SystemExit(
        f"expected {expected} valid recipient-trial rows, got {valid}; "
        f"validity breakdown: {summary['trial_validity']}"
    )
print(f"pilot validity accepted: {valid}/{expected} recipient-trial rows")
PY
done
