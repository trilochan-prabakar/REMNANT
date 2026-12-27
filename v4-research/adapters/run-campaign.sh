#!/usr/bin/env bash
# Shared provenance-first launcher; invoke with bash from an adapter directory.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage (run from an adapter directory containing compose.yaml):
  ../run-campaign.sh \
    --scenario PATH --proxy-url URL --origin-control-url URL \
    --proxy-image IMAGE --output-dir DIR --config FILE [--config FILE ...]

The adapter must already be built and running. Repeat --config for every
effective adapter configuration file. The script captures provenance first,
then runs the Rust experiment runner into the same output directory.
EOF
}

scenario=""
proxy_url=""
origin_control_url=""
proxy_image=""
output_dir=""
configs=()

while (($#)); do
  case "$1" in
    --scenario|--proxy-url|--origin-control-url|--proxy-image|--output-dir|--config)
      if (($# < 2)); then
        echo "missing value for $1" >&2
        usage >&2
        exit 2
      fi
      key="$1"
      value="$2"
      shift 2
      case "$key" in
        --scenario) scenario="$value" ;;
        --proxy-url) proxy_url="$value" ;;
        --origin-control-url) origin_control_url="$value" ;;
        --proxy-image) proxy_image="$value" ;;
        --output-dir) output_dir="$value" ;;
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

if [[ -z "$scenario" || -z "$proxy_url" || -z "$origin_control_url" ||
      -z "$proxy_image" || -z "$output_dir" || ${#configs[@]} -eq 0 ]]; then
  usage >&2
  exit 2
fi

if [[ ! -f compose.yaml ]]; then
  echo "compose.yaml not found; run this script from an adapter directory" >&2
  exit 2
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "$script_dir/../.." && pwd)"

command -v remnant-provenance >/dev/null || {
  echo "remnant-provenance is not installed; run: python -m pip install -e \"$repo_root/v4-research/analysis-python\"" >&2
  exit 127
}
command -v docker >/dev/null
command -v cargo >/dev/null

origin_image="$(docker compose -f compose.yaml images -q origin | head -n 1)"
if [[ -z "$origin_image" ]]; then
  echo "origin image not found; build/start the adapter with docker compose first" >&2
  exit 1
fi

mkdir -p "$output_dir"
provenance_args=(
  --source-root "$repo_root"
  --scenario "$scenario"
  --proxy-image "$proxy_image"
  --origin-image "$origin_image"
  --runner-version "0.1.0"
  --output "$output_dir/provenance.json"
)
for config in "${configs[@]}"; do
  provenance_args+=(--config "$config")
done

remnant-provenance "${provenance_args[@]}"

python - "$output_dir/provenance.json" <<'PY'
import json
import sys
from pathlib import Path

manifest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
proxies = manifest["images"]["proxies"]
if not proxies:
    raise SystemExit("provenance has no inspected proxy image")
missing = [
    item["requested_reference"]
    for item in proxies
    if not item.get("immutable_registry_digest_captured")
]
if missing:
    raise SystemExit(
        "refusing to start a research trial without immutable proxy registry "
        f"digest(s): {', '.join(missing)}"
    )
origin = manifest["images"].get("origin")
if not origin or not origin.get("image_id"):
    raise SystemExit("provenance is missing the controlled origin image ID")
print("provenance gate passed: immutable proxy digest(s) and origin image ID captured")
PY

cargo run --manifest-path "$repo_root/v4-research/runner-rust/Cargo.toml" -- run \
  --scenario "$scenario" \
  --proxy-url "$proxy_url" \
  --origin-control-url "$origin_control_url" \
  --output-dir "$output_dir"
