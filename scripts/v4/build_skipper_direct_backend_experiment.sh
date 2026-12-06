#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "\${BASH_SOURCE[0]}")/../.." && pwd)"
WORK="\${RUNNER_TEMP:-/tmp}/remnant-skipper-v0.28.37-direct-backend-experiment"
SOURCE_COMMIT="dbf1338b8f9c5e8459418606aff3d8c4ea96f519"
SOURCE_TAG="v0.28.37"
DIAGNOSTIC_TRANSFORM="$ROOT/scripts/v4/instrument_skipper_diagnostic.py"
EXPERIMENT_TRANSFORM="$ROOT/scripts/v4/experiment_skipper_direct_backend.py"
OUT="$ROOT/artifacts/skipper-direct-backend-experiment-v0.28.37"

rm -rf "$WORK"
mkdir -p "$ROOT/artifacts"
git clone --quiet --depth 1 --branch "$SOURCE_TAG" https://github.com/zalando/skipper.git "$WORK"
actual_commit="$(git -C "$WORK" rev-parse HEAD)"
if [[ "$actual_commit" != "$SOURCE_COMMIT" ]]; then
  echo "Unexpected Skipper tag resolution: expected $SOURCE_COMMIT, got $actual_commit" >&2
  exit 1
fi

python "$DIAGNOSTIC_TRANSFORM" "$WORK"
python "$EXPERIMENT_TRANSFORM" "$WORK"
gofmt -w "$WORK/filters/cache/filter.go"

(
  cd "$WORK"
  go test ./filters/cache -run '^TestCoalesceCrossUserConfusion$' -count=1 -v
  go build -trimpath -o "$OUT" ./cmd/skipper
)

diagnostic_sha="$(sha256sum "$DIAGNOSTIC_TRANSFORM" | awk '{print $1}')"
experiment_sha="$(sha256sum "$EXPERIMENT_TRANSFORM" | awk '{print $1}')"
source_sha="$(sha256sum "$WORK/filters/cache/filter.go" | awk '{print $1}')"
binary_sha="$(sha256sum "$OUT" | awk '{print $1}')"
cat > "$ROOT/artifacts/skipper-direct-backend-experiment-build.json" <<EOF
{
  "purpose": "diagnostic-only architectural experiment; not an official release image or security-test target",
  "upstream_repository": "https://github.com/zalando/skipper",
  "upstream_tag": "$SOURCE_TAG",
  "upstream_commit": "$actual_commit",
  "go_version": "$(go version)",
  "diagnostic_transformation_script": "scripts/v4/instrument_skipper_diagnostic.py",
  "diagnostic_transformation_script_sha256": "$diagnostic_sha",
  "direct_backend_experiment_script": "scripts/v4/experiment_skipper_direct_backend.py",
  "direct_backend_experiment_script_sha256": "$experiment_sha",
  "modified_source": "filters/cache/filter.go",
  "modified_source_sha256": "$source_sha",
  "binary": "artifacts/skipper-direct-backend-experiment-v0.28.37",
  "binary_sha256": "$binary_sha",
  "experimental_change": "constructs the cold-miss fetch URL from ctx.BackendUrl and ctx.OutgoingHost, then clears RequestURI; preserves the original request headers and path",
  "internal_revalidation_header_added": false,
  "official_release_images_modified": false,
  "experiment_status": "unproven until real-proxy results are inspected"
}
EOF

echo "Built isolated Skipper direct-backend experiment $SOURCE_TAG ($actual_commit)"
cat "$ROOT/artifacts/skipper-direct-backend-experiment-build.json"
