from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location("audit_claims", Path(__file__).resolve().parents[1] / "audit_claims.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_final_evidence_audit_passes():
    result = MODULE.audit(ROOT)
    assert result["phases_indexed"] == 20
    assert result["phase20_trials_valid"] == 180
    assert result["phase20_recipient_rows_valid"] == 540
    assert result["broken_internal_links"] == 0


def test_phase20_result_summary_has_six_confirmatory_cells():
    summary = json.loads((ROOT / "v4-research/research/phase-20/phase20-results-summary.json").read_text())
    assert len(summary["cells"]) == 6
    assert all(cell["valid_trials"] == 30 for cell in summary["cells"])
