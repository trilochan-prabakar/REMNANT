#!/usr/bin/env python3
"""Compare uninstrumented and instrumented homogeneous Trickster T2 controls."""
from __future__ import annotations
import argparse,json,math,statistics
from pathlib import Path
def load(p):
    s=json.loads((p/"analysis-report.json").read_text())["summary"]
    r=json.loads((p/"recipient-results.json").read_text())["recipient_results"]
    if s["recipient_results"]!=15 or s["trial_validity"].get("valid",0)!=15: raise SystemExit(f"{p}: invalid rows {s}")
    return s,r
def dist(v):
    x=sorted(v); q=statistics.quantiles(x,n=4,method="inclusive") if len(x)>1 else [x[0]]*3
    return {"n":len(x),"median":statistics.median(x),"iqr":[q[0],q[2]],"p95_nearest_rank":x[math.ceil(.95*len(x))-1]}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--uninstrumented",required=True,type=Path); p.add_argument("--instrumented",required=True,type=Path); p.add_argument("--output",required=True,type=Path); a=p.parse_args()
    us,ur=load(a.uninstrumented); ins,ir=load(a.instrumented)
    if us["outcomes"]!=ins["outcomes"] or us["outcomes"].get("correct_reuse",0)!=10 or us["outcomes"].get("inconclusive",0)!=5: raise SystemExit(f"functional mismatch: {us['outcomes']} vs {ins['outcomes']}")
    latency={}
    for role,sel in [("leader",lambda r:r["recipient_id"]=="leader-01"),("followers",lambda r:r["recipient_id"]!="leader-01")]:
        latency[role]={}
        for field in ("first_chunk_ms","elapsed_ms"):
            b=dist([r[field] for r in ur if sel(r) and isinstance(r.get(field),(int,float))]); o=dist([r[field] for r in ir if sel(r) and isinstance(r.get(field),(int,float))])
            latency[role][field]={"uninstrumented":b,"instrumented":o,"median_delta_percent":None if b["median"]==0 else (o["median"]-b["median"])/b["median"]*100}
    out={"schema_version":"1.0.0","functional_equivalence":True,"uninstrumented_outcomes":us["outcomes"],"instrumented_outcomes":ins["outcomes"],"latency_comparison":latency,"interpretation":"Five repetitions per arm. Latency deltas are descriptive only; sequential runs are not a randomized paired benchmark and do not support a causal overhead claim."}
    a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(out,indent=2)+"\n")
    print("instrumented/uninstrumented outcomes match; descriptive latency comparison written")
if __name__=="__main__": main()
