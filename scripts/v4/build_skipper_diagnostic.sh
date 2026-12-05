#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORK="${RUNNER_TEMP:-/tmp}/remnant-skipper-v0.28.37-diagnostic"
SOURCE_COMMIT="dbf1338b8f9c5e8459418606aff3d8c4ea96f519"
SOURCE_TAG="v0.28.37"
PATCH="$ROOT/tests/v4/skipper-diagnostic/coalesce-diagnostics.patch"
OUT="$ROOT/artifacts/skipper-diagnostic-v0.28.37"

rm -rf "$WORK"
mkdir -p "$ROOT/artifacts"
git clone --quiet --depth 1 --branch "$SOURCE_TAG" https://github.com/zalando/skipper.git "$WORK"
actual_commit="$(git -C "$WORK" rev-parse HEAD)"
if [[ "$actual_commit" != "$SOURCE_COMMIT" ]]; then
  echo "Unexpected Skipper tag resolution: expected $SOURCE_COMMIT, got $actual_commit" >&2
  exit 1
fi

git -C "$WORK" apply --check "$PATCH"
git -C "$WORK" apply "$PATCH"

(
  cd "$WORK"
  go test ./filters/cache -run '^TestCoalesceCrossUserConfusion$' -count=1 -v
  go build -trimpath -o "$OUT" ./cmd/skipper
)

patch_sha="$(sha256sum "$PATCH" | awk '{print $1}')"
binary_sha="$(sha256sum "$OUT" | awk '{print $1}')"
cat > "$ROOT/artifacts/skipper-diagnostic-build.json" <<EOF
{
  "purpose": "diagnostic-only; not a security-test target",
  "upstream_repository": "https://github.com/zalando/skipper",
  "upstream_tag": "$SOURCE_TAG",
  "upstream_commit": "$actual_commit",
  "go_version": "$(go version)",
  "patch": "tests/v4/skipper-diagnostic/coalesce-diagnostics.patch",
  "patch_sha256": "$patch_sha",
  "binary": "artifacts/skipper-diagnostic-v0.28.37",
  "binary_sha256": "$binary_sha",
  "instrumentation": [
    "records the actual singleflight res.Err and nil-value state at the receive site",
    "records the actual f.fetch error returned from the coalescing leader",
    "records whether the cloned request still has RequestURI set",
    "records io.ReadAll response-body errors separately",
    "does not log request headers, credentials, or response bodies"
  ]
}
EOF

echo "Built diagnostic Skipper $SOURCE_TAG ($actual_commit)"
cat "$ROOT/artifacts/skipper-diagnostic-build.json"
