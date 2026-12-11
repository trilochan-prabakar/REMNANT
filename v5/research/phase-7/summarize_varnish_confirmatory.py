#!/usr/bin/env python3
"""Audit 100-trial Varnish T1 baseline and tenant-partitioned mitigation controls."""
from __future__ import annotations
import argparse, collections, json, math, statistics
from pathlib import Path
import yaml

def wilson(k,n,z=1.959963984540054):
    if not n: return [None,None]
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [c-h,c+h]

def load_cell(root,filename):
    name=filename.removesuffix(".example.yaml")
    d=root/name
    report=json.loads((d/"analysis-report.json").read_text())
    rows=report["results"]
    scenario=yaml.safe_load((d/"scenario.yaml").read_text())
    reps=int(scenario["repetitions"]); followers=scenario["cohort"]["followers"]
    leader=scenario["cohort"]["leader"]
    ineligible=[f for f in followers if f["request_context"]["tenant"]!=leader["request_context"]["tenant"]]
    eligible=[f for f in followers if f not in ineligible]
    expected_rows=reps*(1+len(followers))
    if report["summary"]["recipient_results"]!=expected_rows or report["summary"]["trial_validity"].get("valid",0)!=expected_rows:
        raise SystemExit(f"{d}: expected {expected_rows} valid rows, got {report['summary']}")
    grouped=collections.defaultdict(list)
    for row in rows: grouped[row["trial_id"]].append(row)
    if len(grouped)!=reps: raise SystemExit(f"{d}: expected {reps} trials, got {len(grouped)}")
    origin_counts=[]
    for op in sorted(d.glob("origin-trial-*.jsonl")):
        events=[json.loads(x) for x in op.read_text().splitlines() if x.strip()]
        origin_counts.append(sum(e["event_type"]=="origin_request_received" for e in events))
    if len(origin_counts)!=reps: raise SystemExit(f"{d}: expected {reps} origin logs, got {len(origin_counts)}")
    return d,scenario,grouped,eligible,ineligible,origin_counts,report["summary"]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--baseline-root",required=True,type=Path)
    p.add_argument("--partitioned-root",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    filenames=[
      "E10-mixed-eligibility-progressive-t1-confirmatory-100.example.yaml",
      "E10-all-ineligible-progressive-t1-confirmatory-100.example.yaml"
    ]
    results={}
    for filename in filenames:
      key="mixed" if filename.startswith("E10-mixed") else "all_ineligible"
      b=load_cell(a.baseline_root,filename)
      t=load_cell(a.partitioned_root,filename)
      for label,cell,expected_unauthorized in [("baseline",b,True),("tenant_partitioned",t,False)]:
        d,sc,groups,eligible,ineligible,origins,summ=cell
        trial_unauthorized=0; trial_partitioned=0; trial_reuse=0
        for trial,rows in groups.items():
          by={r["recipient_id"]:r["outcome"] for r in rows}
          if any(by.get(f["recipient_id"])=="unauthorized_reuse" for f in ineligible): trial_unauthorized+=1
          if all(by.get(f["recipient_id"])=="correct_partition" for f in ineligible): trial_partitioned+=1
          if eligible and all(by.get(f["recipient_id"])=="correct_reuse" for f in eligible): trial_reuse+=1
        expected_unauthorized_rows=100*len(ineligible) if expected_unauthorized else 0
        expected_partition_rows=0 if expected_unauthorized else 100*len(ineligible)
        if summ["outcomes"].get("unauthorized_reuse",0)!=expected_unauthorized_rows:
            raise SystemExit(f"{key} {label}: expected unauthorized_reuse={expected_unauthorized_rows}, got {summ['outcomes']}")
        if summ["outcomes"].get("correct_partition",0)!=expected_partition_rows:
            raise SystemExit(f"{key} {label}: expected correct_partition={expected_partition_rows}, got {summ['outcomes']}")
        if summ["outcomes"].get("inconclusive",0)!=100:
            raise SystemExit(f"{key} {label}: expected 100 intentionally inconclusive leader rows, got {summ['outcomes']}")
        if expected_unauthorized and trial_unauthorized!=100:
            raise SystemExit(f"{key} baseline: expected unauthorized reuse in 100/100 trials, got {trial_unauthorized}")
        if not expected_unauthorized and trial_unauthorized!=0:
            raise SystemExit(f"{key} tenant partitioned: unexpected unauthorized reuse in {trial_unauthorized}/100 trials")
        if not expected_unauthorized and trial_partitioned!=100:
            raise SystemExit(f"{key} tenant partitioned: expected all ineligible followers partitioned in 100/100 trials, got {trial_partitioned}")
        if eligible and trial_reuse!=100:
            raise SystemExit(f"{key} {label}: expected same-tenant eligible reuse in 100/100 trials, got {trial_reuse}")
        expected_origin=1+len(ineligible) if label=="tenant_partitioned" else 1
        if set(origins)!={expected_origin}: raise SystemExit(f"{key} {label}: expected {expected_origin} origin requests/trial, got {collections.Counter(origins)}")
        expected_reuse=100*len(eligible)
        if summ["outcomes"].get("correct_reuse",0)!=expected_reuse: raise SystemExit(f"{key} {label}: unexpected same-tenant reuse count {summ['outcomes']}")
        results[f"{key}_{label}"]={
          "scenario_id":sc["scenario_id"],"trials":len(groups),"valid_recipient_rows":summ["recipient_results"],
          "outcomes":summ["outcomes"],"unauthorized_trial_count":trial_unauthorized,
          "unauthorized_trial_rate_wilson_95":wilson(trial_unauthorized,100),
          "all_ineligible_partitioned_trial_count":trial_partitioned,
          "all_ineligible_partitioned_trial_rate_wilson_95":wilson(trial_partitioned,100),
          "same_tenant_eligible_reuse_trial_count":trial_reuse,
          "origin_requests_per_trial":dict(collections.Counter(origins))
        }
    out={"schema_version":"1.0.0","confirmatory_trials_per_cell":100,"cells":results,"interpretation":"Trial is the independent unit. Recipient rows within a trial are not treated as independent. The baseline VCL omits tenant from its cache hash; the mitigation VCL adds X-Remnant-Context-Tenant and otherwise preserves the tested VCL behavior."}
    a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(out,indent=2)+"\n")
    print("100-trial Varnish baseline/tenant-partitioned confirmatory controls passed the declared outcome gates")
if __name__=="__main__": main()
