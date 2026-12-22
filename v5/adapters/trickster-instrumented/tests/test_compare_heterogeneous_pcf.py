from __future__ import annotations
import importlib.util
import json
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("compare_heterogeneous_pcf", ROOT / "compare_heterogeneous_pcf.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def report(path: Path, outcome: str = "correct_partition", digest: str = "abc") -> None:
    rows = []
    for repetition in range(1, 6):
        for recipient in ("leader-01", "follower-01", "follower-02"):
            rows.append({
                "repetition": repetition, "recipient_id": recipient,
                "trial_validity": "valid",
                "outcome": "inconclusive" if recipient == "leader-01" else outcome,
                "completion": "complete", "status_code": 200,
                "body_sha256": digest, "body_bytes": 42,
            })
    path.mkdir(parents=True)
    (path / "analysis-report.json").write_text(json.dumps({
        "scenario_id": "E10_TEST", "results": rows,
    }), encoding="utf-8")


def test_equivalence_accepts_identical_recipient_outcomes(tmp_path: Path) -> None:
    a, b = tmp_path / "instrumented", tmp_path / "plain"
    report(a)
    report(b)
    result = MODULE.compare(a, b)
    assert result["equivalent"] is True
    assert result["recipient_rows_compared"] == 15


def test_equivalence_rejects_outcome_drift(tmp_path: Path) -> None:
    a, b = tmp_path / "instrumented", tmp_path / "plain"
    report(a, outcome="correct_partition")
    report(b, outcome="unauthorized_reuse")
    with pytest.raises(SystemExit, match="equivalence failed"):
        MODULE.compare(a, b)


def test_equivalence_rejects_body_digest_drift(tmp_path: Path) -> None:
    a, b = tmp_path / "instrumented", tmp_path / "plain"
    report(a, digest="aaa")
    report(b, digest="bbb")
    with pytest.raises(SystemExit, match="equivalence failed"):
        MODULE.compare(a, b)
