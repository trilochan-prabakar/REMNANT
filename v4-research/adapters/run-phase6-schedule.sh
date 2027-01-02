#!/usr/bin/env bash
# Run phase-controlled schedule probes while preserving unsupported/timeouts.
set -uo pipefail

usage() {
  echo "Usage: run-phase6-schedule.sh --adapter-dir DIR --proxy-url URL --origin-control-url URL --proxy-image IMAGE --output-root DIR --scenario FILE [--scenario FILE ...] --config FILE [--config FILE ...]"
}

adapter_dir="" proxy_url="" control_url="" proxy_image="" output_root=""
scenarios=() configs=()
while (($#)); do
  case "$1" in
    --adapter-dir|--proxy-url|--origin-control-url|--proxy-image|--output-root|--scenario|--config)
      if (($# < 2)); then usage >&2; exit 2; fi
      key="$1"; value="$2"; shift 2
      case "$key" in
        --adapter-dir) adapter_dir="$value" ;;
        --proxy-url) proxy_url="$value" ;;
        --origin-control-url) control_url="$value" ;;
        --proxy-image) proxy_image="$value" ;;
        --output-root) output_root="$value" ;;
        --scenario) scenarios+=("$value") ;;
        --config) configs+=("$value") ;;
      esac
      ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done
if [[ -z "$adapter_dir" || -z "$proxy_url" || -z "$control_url" || -z "$proxy_image" || -z "$output_root" || ${#scenarios[@]} -eq 0 || ${#configs[@]} -eq 0 ]]; then
  usage >&2; exit 2
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "$script_dir/../.." && pwd)"
adapter_path="$repo_root/$adapter_dir"
mkdir -p "$repo_root/$output_root"
cd "$adapter_path"

for scenario in "${scenarios[@]}"; do
  scenario_path="$repo_root/$scenario"
  name="$(basename "$scenario_path" .example.yaml)"
  run_dir="$repo_root/$output_root/$name"
  mkdir -p "$run_dir"
  args=(--scenario "$scenario_path" --proxy-url "$proxy_url" --origin-control-url "$control_url" --proxy-image "$proxy_image" --output-dir "$run_dir")
  for config in "${configs[@]}"; do args+=(--config "$config"); done

  runner_exit=0
  if bash "$script_dir/run-campaign.sh" "${args[@]}"; then
    runner_exit=0
  else
    runner_exit=$?
    echo "Runner returned $runner_exit for $name; preserving any partial evidence."
  fi

  shopt -s nullglob
  runner_files=("$run_dir"/trial-*.jsonl)
  origin_files=("$run_dir"/origin-trial-*.jsonl)
  if [[ -f "$run_dir/recipient-results.json" && ${#runner_files[@]} -gt 0 && ${#origin_files[@]} -gt 0 ]]; then
    analysis_args=(--scenario "$scenario_path" --results "$run_dir/recipient-results.json" --output "$run_dir/analysis-report.json")
    for file in "${runner_files[@]}"; do analysis_args+=(--runner-events "$file"); done
    for file in "${origin_files[@]}"; do analysis_args+=(--origin-events "$file"); done
    remnant-analyze "${analysis_args[@]}" || echo "Analysis reported an issue for $name; inspect preserved report inputs."
  fi
  printf '{"scenario":"%s","runner_exit_code":%d,"analysis_present":%s}\n' "$name" "$runner_exit" "$([[ -f "$run_dir/analysis-report.json" ]] && echo true || echo false)" > "$run_dir/schedule-execution.json"
done
