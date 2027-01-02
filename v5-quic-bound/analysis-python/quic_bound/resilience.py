"""Phase 7 validator for isolated QUIC network-impairment trials."""
from __future__ import annotations
import argparse, json
from pathlib import Path
SCENARIOS={"delay","loss","reorder","rate"}
def evaluate(root:Path):
    rows=[]
    for scenario in sorted(SCENARIOS):
        for mode in ("safe","fault"):
            path=root/f"{scenario.upper()}-{mode.upper()}"/"summary.json"
            if not path.is_file(): raise ValueError(f"missing summary: {path}")
            row=json.loads(path.read_text(encoding="utf-8"))
            if row.get("mode")!=mode or row.get("requested_concurrency")!=10: raise ValueError(f"trial metadata mismatch: {path}")
            expected=0 if mode=="safe" else 27
            if row.get("wrong_tenant_requests")!=expected: raise ValueError(f"{scenario}/{mode}: expected {expected} wrong-tenant requests, got {row.get('wrong_tenant_requests')}")
            trial=path.parent
            impairment=(trial/"impairment.txt").read_text(encoding="utf-8").strip() if (trial/"impairment.txt").is_file() else ""
            if not impairment or any(not (trial/name).is_file() for name in ("client-qdisc.txt","server-qdisc.txt")): raise ValueError(f"{scenario}/{mode}: missing impairment/qdisc evidence")
            if any(not (trial/name).is_file() for name in ("traffic.pcapng","wire.jsonl")): raise ValueError(f"{scenario}/{mode}: missing packet or decrypted wire evidence")
            rows.append({"scenario":scenario,"mode":mode,"impairment":impairment,"requests":row["total_requests"],"wrong_tenant_requests":row["wrong_tenant_requests"],"p95_latency_ms":row["latency_ms"]["p95"]})
    return {"phase":7,"scenario_count":len(SCENARIOS),"trial_count":len(rows),"safe_wrong_tenant_total":sum(x["wrong_tenant_requests"] for x in rows if x["mode"]=="safe"),"fault_wrong_tenant_total":sum(x["wrong_tenant_requests"] for x in rows if x["mode"]=="fault"),"trials":rows,"status":"PASS"}
def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--root",type=Path,required=True)
    args=parser.parse_args(); result=evaluate(args.root)
    (args.root/"phase7-summary.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\\n",encoding="utf-8")
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__": main()
