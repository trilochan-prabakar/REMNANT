#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORK="${RUNNER_TEMP:-/tmp}/remnant-skipper-v0.28.37-diagnostic"
SOURCE_COMMIT="dbf1338b8f9c5e8459418606aff3d8c4ea96f519"
SOURCE_TAG="v0.28.37"
TRANSFORM="$ROOT/scripts/v4/instrument_skipper_diagnostic.py"
OUT="$ROOT/artifacts/skipper-diagnostic-v0.28.37"

rm -rf "$WORK"
mkdir -p "$ROOT/artifacts"
git clone --quiet --depth 1 --branch "$SOURCE_TAG" https://github.com/zalando/skipper.git "$WORK"
actual_commit="$(git -C "$WORK" rev-parse HEAD)"
if [[ "$actual_commit" != "$SOURCE_COMMIT" ]]; then
  echo "Unexpected Skipper tag resolution: expected $SOURCE_COMMIT, got $actual_commit" >&2
  exit 1
fi

python "$TRANSFORM" "$WORK"
gofmt -w "$WORK/filters/cache/filter.go"

(
  cd "$WORK"
  go test ./filters/cache -run '^TestCoalesceCrossUserConfusion$' -count=1 -v
  go build -trimpath -o "$OUT" ./cmd/skipper
)

transform_sha="$(sha256sum "$TRANSFORM" | awk '{print $1}')"
source_sha="$(sha256sum "$WORK/filters/cache/filter.go" | awk '{print $1}')"
binary_sha="$(sha256sum "$OUT" | awk '{print $1}')"
cat > "$ROOT/artifacts/skipper-diagnostic-build.json" <<EOF
{
  "purpose": "diagnostic-only; not an official release image or security-test target",
  "upstream_repository": "https://github.com/zalando/skipper",
  "upstream_tag": "$SOURCE_TAG",
  "upstream_commit": "$actual_commit",
  "go_version": "$(go version)",
  "transformation_script": "scripts/v4/instrument_skipper_diagnostic.py",
  "transformation_script_sha256": "$transform_sha",
  "modified_source": "filters/cache/filter.go",
  "modified_source_sha256": "$source_sha",
  "binary": "artifacts/skipper-diagnostic-v0.28.37",
  "binary_sha256": "$binary_sha",
  "instrumentation": [
    "records whether the cold-miss clone has an absolute URL and a server-side RequestURI",
    "counts calls after singleflight DoChan has synchronously registered the caller",
    "counts actual cold-miss singleflight leaders",
    "records fetch and response-body read errors separately",
    "records singleflight error, nil-value, and shared-result state",
    "does not log request headers, credentials, cache keys, URL paths, or response bodies",
    "clears the server-side RequestURI on the cloned request before the standard Go HTTP client fetch, as required for client requests"
  ]
}
EOF

echo "Built diagnostic Skipper $SOURCE_TAG ($actual_commit)"
cat "$ROOT/artifacts/skipper-diagnostic-build.json"
