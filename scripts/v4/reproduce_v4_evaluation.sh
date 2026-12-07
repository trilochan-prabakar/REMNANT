#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

PYTHON_BIN="${PYTHON_BIN:-python3.12}"
OUT_DIR="${OUT_DIR:-artifacts}"
mkdir -p "$OUT_DIR"

"$PYTHON_BIN" -m pytest -q
"$PYTHON_BIN" scripts/v4/run_cumulative_ablation.py \
  --repetitions 30 \
  --output "$OUT_DIR/v4-cumulative-ablation.json"
"$PYTHON_BIN" scripts/v4/evaluate_dataset.py \
  --input tests/fixtures/v4/reference-evaluation.jsonl \
  --output "$OUT_DIR/v4-reference-evaluation-report.json"

REPORT_DIR="$OUT_DIR" "$PYTHON_BIN" - <<'PY'
import json
import os
from pathlib import Path

ablation = json.loads((Path(os.environ["REPORT_DIR"]) / "v4-cumulative-ablation.json").read_text())
assert ablation["record_count"] == 150
for condition in "ABCDE":
    summary = ablation["condition_summaries"][condition]
    assert summary["attempted"] == 30
    assert summary["valid"] == 30
    assert summary["invalid"] == 0
assert ablation["condition_summaries"]["E"]["oracle_metrics"]["recall"] == 1.0
print("A–E reproduction integrity checks passed.")
PY

echo "Reproduction reports written under: $OUT_DIR"
