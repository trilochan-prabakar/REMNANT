#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 2 ]]; then echo "usage: $0 ORIGIN_CONTROL_URL PROXY_URL" >&2; exit 2; fi
control="${1%/}"; proxy="${2%/}"
repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
out="$repo_root/v5/adapters/nginx-trusted-identity/artifacts/confirmatory/I05-invalid-credential"
mkdir -p "$out"
python - "$control" "$proxy" "$out/invalid-credential-results.jsonl" <<'PY'
import json,sys,urllib.error,urllib.parse,urllib.request
from pathlib import Path
control,proxy,out=sys.argv[1:]
def req(url,method="GET",data=None,headers=None):
    q=urllib.request.Request(url,data=data,headers=headers or {},method=method)
    try:
        with urllib.request.urlopen(q,timeout=10) as r: return r.status,r.read()
    except urllib.error.HTTPError as e:
        b=e.read();e.close();return e.code,b
def post(url,obj):
    status,body=req(url,"POST",json.dumps(obj).encode(),{"Content-Type":"application/json"})
    if status not in (200,201): raise RuntimeError(f"POST {url} returned {status}: {body[:200]!r}")
records=[]
for i in range(1,31):
    eid=f"phase9-I05-confirmatory-{i:02d}"
    valid=f"opaque-synthetic-valid-I05-{i:02d}"
    invalid=f"opaque-synthetic-invalid-I05-{i:02d}"
    registered=False
    try:
        post(control+"/v1/control/identities",{"experiment_id":eid,"credentials":{"valid-control-credential":{"principal":"principal-a","tenant":"tenant-a","plan":"basic","token":valid}}})
        registered=True
        post(control+"/v1/control/experiments",{"experiment_id":eid,"trial_id":eid,"scenario_id":"I05_INVALID_CREDENTIAL","status":200,"headers":{"Cache-Control":"public, max-age=60","Content-Type":"text/plain"},"body":"I05-warm-cache-canary","hold_headers":False,"hold_body":False,"gate_after_first_chunk":False})
        url=proxy+"/v1/response?experiment_id="+urllib.parse.quote(eid)
        warm_status,warm_body=req(url,headers={"Authorization":"Bearer "+valid,"X-Remnant-Context-Tenant":"tenant-a"})
        if warm_status!=200 or warm_body!=b"I05-warm-cache-canary": raise RuntimeError(f"warm-up failed: {warm_status} {warm_body!r}")
        status,before=req(control+"/v1/control/events?after=0&limit=5000")
        if status!=200: raise RuntimeError("could not snapshot origin event sequence")
        before_events=json.loads(before).get("events",[])
        seq=max((e.get("sequence",0) for e in before_events),default=0)
        invalid_status,_=req(url,headers={"Authorization":"Bearer "+invalid,"X-Remnant-Context-Tenant":"tenant-a"})
        status,after=req(control+f"/v1/control/events?after={seq}&limit=5000")
        if status!=200: raise RuntimeError("could not read origin event delta")
        delta=json.loads(after).get("events",[])
        decisions=[e for e in delta if e.get("event_type")=="identity_authentication_decision" and e.get("experiment_id")==eid]
        arrivals=[e for e in delta if e.get("event_type")=="origin_request_received" and e.get("experiment_id")==eid]
        if invalid_status!=401 or len(decisions)!=1: raise RuntimeError(f"invalid auth decision/status mismatch: {invalid_status}, {len(decisions)}")
        decision=decisions[0].get("payload",{})
        if decision.get("decision")!="rejected" or decision.get("reason")!="credential_not_recognized": raise RuntimeError(f"unexpected rejection: {decision}")
        if arrivals: raise RuntimeError(f"invalid request reached protected origin: {len(arrivals)}")
        records.append({"sequence":i,"experiment_id":eid,"warm_status":warm_status,"invalid_status":invalid_status,"decision":decision,"origin_requests_after_invalid":0,"result":"rejected_before_origin_after_cache_warmup"})
    finally:
        if registered: req(control+"/v1/control/experiments/"+eid+"/delete",method="DELETE")
    print(f"I05 {i}/30 passed")
Path(out).write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in records),encoding="utf-8")
print("I05: 30/30 invalid credentials rejected after warm-up; zero protected-origin requests")
PY
