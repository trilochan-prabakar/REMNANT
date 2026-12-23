from __future__ import annotations
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("verify_cross_proxy", ROOT / "verify_cross_proxy.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)

def test_expected_phase_and_outcomes_are_proxy_specific():
    assert MODULE.EXPECTED[("ats", "E10_P20_MIXED_T2")][0] == "T2"
    assert MODULE.EXPECTED[("ats", "E10_P20_MIXED_T2")][1]["follower-same-tenant"] == "correct_fallback"
    assert MODULE.EXPECTED[("trickster", "E10_P20_MIXED_T2")][1]["follower-same-tenant"] == "correct_reuse"

def test_every_follower_has_a_predeclared_safe_outcome():
    for (_, _), (_, outcomes) in MODULE.EXPECTED.items():
        assert len(outcomes) == 2
        assert all(value in {"correct_reuse", "correct_fallback", "correct_partition"} for value in outcomes.values())
