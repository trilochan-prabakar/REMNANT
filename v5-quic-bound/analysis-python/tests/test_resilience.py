from pathlib import Path
import json
import pytest
from quic_bound.resilience import evaluate

def make_trial(root, scenario, mode, wrong):
    path=root/f"{scenario.upper()}-{mode.upper()}"; path.mkdir(parents=True)
    (path/"summary.json").write_text(json.dumps({"mode":mode,"requested_concurrency":10,"wrong_tenant_requests":wrong,"total_requests":31,"latency_ms":{"p95":12.3}}))
    (path/"impairment.txt").write_text("delay 40ms 8ms")
    for name in ("client-qdisc.txt","server-qdisc.txt","traffic.pcapng","wire.jsonl"): (path/name).write_text("evidence")

def test_phase7_accepts_complete_safe_and_fault_matrix(tmp_path):
    for scenario in ("delay","loss","reorder","rate"):
        make_trial(tmp_path,scenario,"safe",0); make_trial(tmp_path,scenario,"fault",27)
    result=evaluate(tmp_path)
    assert result["trial_count"]==8 and result["safe_wrong_tenant_total"]==0
    assert result["fault_wrong_tenant_total"]==108

def test_phase7_rejects_safe_misroute(tmp_path):
    for scenario in ("delay","loss","reorder","rate"):
        make_trial(tmp_path,scenario,"safe",1); make_trial(tmp_path,scenario,"fault",27)
    with pytest.raises(ValueError,match="expected 0"): evaluate(tmp_path)

def test_phase7_rejects_missing_wire_evidence(tmp_path):
    for scenario in ("delay","loss","reorder","rate"):
        make_trial(tmp_path,scenario,"safe",0); make_trial(tmp_path,scenario,"fault",27)
    (tmp_path/"LOSS-SAFE"/"wire.jsonl").unlink()
    with pytest.raises(ValueError,match="missing packet or decrypted wire"): evaluate(tmp_path)
