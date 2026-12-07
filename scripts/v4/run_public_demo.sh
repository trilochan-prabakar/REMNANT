#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

OUT_DIR="${OUT_DIR:-artifacts/v4-public-demo}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT_DIR"

UNSAFE_DB="$OUT_DIR/unsafe-$STAMP.sqlite3"
SAFE_DB="$OUT_DIR/safe-$STAMP.sqlite3"

remnant-v4 demo --mode unsafe --database "$UNSAFE_DB" > "$OUT_DIR/unsafe-run.json"
UNSAFE_RUN_ID="$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["run_id"])' "$OUT_DIR/unsafe-run.json")"
remnant-v4 verify --database "$UNSAFE_DB" --run-id "$UNSAFE_RUN_ID" > "$OUT_DIR/unsafe-verify.json"
remnant-v4 export --database "$UNSAFE_DB" --run-id "$UNSAFE_RUN_ID" --output "$OUT_DIR/unsafe-evidence.json"

remnant-v4 demo --mode safe --database "$SAFE_DB" > "$OUT_DIR/safe-run.json"
SAFE_RUN_ID="$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["run_id"])' "$OUT_DIR/safe-run.json")"
remnant-v4 verify --database "$SAFE_DB" --run-id "$SAFE_RUN_ID" > "$OUT_DIR/safe-verify.json"
remnant-v4 export --database "$SAFE_DB" --run-id "$SAFE_RUN_ID" --output "$OUT_DIR/safe-evidence.json"

python - "$OUT_DIR" <<'PY'
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
unsafe = json.loads((out / "unsafe-run.json").read_text(encoding="utf-8"))
safe = json.loads((out / "safe-run.json").read_text(encoding="utf-8"))
unsafe_verify = json.loads((out / "unsafe-verify.json").read_text(encoding="utf-8"))
safe_verify = json.loads((out / "safe-verify.json").read_text(encoding="utf-8"))
unsafe_evidence = json.loads((out / "unsafe-evidence.json").read_text(encoding="utf-8"))
safe_evidence = json.loads((out / "safe-evidence.json").read_text(encoding="utf-8"))

assert unsafe["mode"] == "unsafe"
assert unsafe["leader_status"] == 200
assert unsafe["follower_status"] == 200
assert unsafe["follower_returned_principal"] == "alice"
assert unsafe["follower_classification"] == "unsafe"
assert unsafe["evidence_integrity_valid"] is True

assert safe["mode"] == "safe"
assert safe["leader_status"] == 200
assert safe["follower_status"] == 403
assert safe["follower_returned_principal"] is None
assert safe["follower_classification"] == "safe"
assert safe["evidence_integrity_valid"] is True

assert unsafe_verify["integrity_valid"] is True
assert safe_verify["integrity_valid"] is True
assert unsafe_evidence["integrity_valid"] is True
assert safe_evidence["integrity_valid"] is True

for evidence in (unsafe_evidence, safe_evidence):
    rendered = json.dumps(evidence, sort_keys=True)
    assert "synthetic-content:" not in rendered
    assert '"canary":' not in rendered

summary = {
    "demonstration": "REMNANT V4 / PRISM-Cache synthetic safe-vs-unsafe comparison",
    "unsafe_control": {
        "leader_status": unsafe["leader_status"],
        "follower_status": unsafe["follower_status"],
        "follower_received_principal": unsafe["follower_returned_principal"],
        "classification": unsafe["follower_classification"],
        "evidence_integrity_valid": unsafe["evidence_integrity_valid"],
    },
    "safe_control": {
        "leader_status": safe["leader_status"],
        "follower_status": safe["follower_status"],
        "follower_received_principal": safe["follower_returned_principal"],
        "classification": safe["follower_classification"],
        "evidence_integrity_valid": safe["evidence_integrity_valid"],
    },
    "evidence_exports_body_free": True,
}
(out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps(summary, indent=2, sort_keys=True))
PY

echo "Public demonstration evidence written to: $OUT_DIR"
