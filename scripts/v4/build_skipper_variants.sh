#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORK="${RUNNER_TEMP:-/tmp}/remnant-skipper-v0.28.37-shared-build"
SOURCE_COMMIT="dbf1338b8f9c5e8459418606aff3d8c4ea96f519"
SOURCE_TAG="v0.28.37"
DIAG="$ROOT/scripts/v4/instrument_skipper_diagnostic.py"
LOOPBACK="$ROOT/scripts/v4/experiment_skipper_loopback.py"
DIRECT="$ROOT/scripts/v4/experiment_skipper_direct_backend.py"
ARTIFACTS="$ROOT/artifacts"

mkdir -p "$ARTIFACTS"
rm -rf "$WORK"
git clone --quiet --depth 1 --branch "$SOURCE_TAG" https://github.com/zalando/skipper.git "$WORK"
actual_commit="$(git -C "$WORK" rev-parse HEAD)"
if [[ "$actual_commit" != "$SOURCE_COMMIT" ]]; then
  echo "Unexpected Skipper tag resolution: expected $SOURCE_COMMIT, got $actual_commit" >&2
  exit 1
fi

FILTER="$WORK/filters/cache/filter.go"
restore_upstream_filter() {
  git -C "$WORK" show "$SOURCE_COMMIT:filters/cache/filter.go" > "$FILTER"
}

build_variant() {
  local name="$1"
  local experiment_transform="$2"
  local output="$3"
  local manifest="$4"
  local experiment_label="$5"

  restore_upstream_filter
  python "$DIAG" "$WORK"
  if [[ -n "$experiment_transform" ]]; then
    python "$experiment_transform" "$WORK"
  fi
  gofmt -w "$FILTER"

  echo "::group::Build $name"
  timeout 15m go build -trimpath -o "$ARTIFACTS/$output" ./cmd/skipper
  local source_sha diagnostic_sha binary_sha experiment_sha
  source_sha="$(sha256sum "$FILTER" | awk '{print $1}')"
  diagnostic_sha="$(sha256sum "$DIAG" | awk '{print $1}')"
  binary_sha="$(sha256sum "$ARTIFACTS/$output" | awk '{print $1}')"
  experiment_sha=""
  if [[ -n "$experiment_transform" ]]; then
    experiment_sha="$(sha256sum "$experiment_transform" | awk '{print $1}')"
  fi

  python - "$ARTIFACTS/$manifest" "$name" "$SOURCE_TAG" "$actual_commit" "$(go version)" "$diagnostic_sha" "$source_sha" "$output" "$binary_sha" "$experiment_label" "$experiment_sha" <<'PY'
import json, sys
(path, name, tag, commit, go_version, diagnostic_sha, source_sha,
 binary, binary_sha, experiment, experiment_sha) = sys.argv[1:]
data = {
    "purpose": "diagnostic-only; not an official Skipper release image or production patch",
    "variant": name,
    "upstream_repository": "https://github.com/zalando/skipper",
    "upstream_tag": tag,
    "upstream_commit": commit,
    "go_version": go_version,
    "diagnostic_transformation_script": "scripts/v4/instrument_skipper_diagnostic.py",
    "diagnostic_transformation_script_sha256": diagnostic_sha,
    "experiment": experiment,
    "experiment_transformation_script_sha256": experiment_sha or None,
    "modified_source": "filters/cache/filter.go",
    "modified_source_sha256": source_sha,
    "binary": "artifacts/" + binary,
    "binary_sha256": binary_sha,
    "official_release_images_modified": False,
    "status": "built; runtime acceptance remains pending"
}
with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
    f.write("\\n")
PY
  echo "Built $name: $ARTIFACTS/$output"
  cat "$ARTIFACTS/$manifest"
  echo "::endgroup::"
}

cd "$WORK"
echo "Go toolchain: $(go version)"
echo "Upstream source: $actual_commit"
echo "Shared Go module/build caches: GOMODCACHE=$(go env GOMODCACHE), GOCACHE=$(go env GOCACHE)"

# Run the upstream security regression once against the diagnostic-only source.
restore_upstream_filter
python "$DIAG" "$WORK"
gofmt -w "$FILTER"
echo "::group::Focused upstream Skipper cache regression"
timeout 12m go test ./filters/cache -run '^TestCoalesceCrossUserConfusion$' -count=1 -v
echo "::endgroup::"

# All three binaries use one clone and one persistent Go build/module cache.
build_variant "diagnostic" "" \
  "skipper-diagnostic-v0.28.37" "skipper-diagnostic-build.json" \
  "Instrumentation only; no request routing or fetch behavior changes"
build_variant "loopback experiment" "$LOOPBACK" \
  "skipper-loopback-experiment-v0.28.37" "skipper-loopback-experiment-build.json" \
  "Replays the original inbound request through Skipper's own listener"
build_variant "direct-backend experiment" "$DIRECT" \
  "skipper-direct-backend-experiment-v0.28.37" "skipper-direct-backend-experiment-build.json" \
  "Constructs the cold-miss fetch URL from backend URL and outgoing host"

echo "All diagnostic and experimental Skipper binaries built from one pinned source clone."
