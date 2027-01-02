"""Validate Phase 6 concurrency evidence and compute latency summaries."""
from __future__ import annotations
import argparse, json, math
from pathlib import Path

def read(path:Path):
    rows=[]
    for n,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if line.strip():
            value=json.loads(line)
            if not isinstance(value,dict): raise ValueError(f"{path}:{n}: expected object")
            rows.append(value)
    return rows

def percentile(values:list[float],p:float)->float:
    ordered=sorted(values)
    if not ordered: return 0.0
    index=max(0,math.ceil(p*len(ordered))-1)
    return round(ordered[index],3)

def evaluate(client,wire,gateway,backends,mode:str,concurrency:int,requests_per_tenant:int):
    expected_count=1+10*requests_per_tenant
    ids=[x.get("experiment_id") for x in client]
    if len(client)!=expected_count or len(set(ids))!=expected_count or None in ids:
        raise ValueError(f"client request count/identity mismatch: expected {expected_count}, got {len(client)}")
    if any(x.get("protocol")!="h3" or x.get("connection_scope")!="one_quic_connection" for x in client):
        raise ValueError("client did not record HTTP/3 over one connection")
    peaks={x.get("observed_peak_concurrency") for x in client}
    if peaks!={min(concurrency,10*requests_per_tenant)}:
        raise ValueError(f"observed concurrency did not reach requested level: {peaks}")
    if len(wire)!=expected_count or {x.get("experiment_id") for x in wire}!=set(ids):
        raise ValueError("decrypted wire request set does not match client request set")
    if len({x.get("connection_id") for x in wire})!=1 or len({x.get("stream_id") for x in wire})!=expected_count:
        raise ValueError("wire evidence does not prove unique concurrent streams on one QUIC path")
    routes=[x for x in gateway if x.get("type")=="gateway_route_selected"]
    if len(routes)!=expected_count or {x.get("experiment_id") for x in routes}!=set(ids):
        raise ValueError("gateway route evidence is incomplete or duplicated")
    if len({x.get("connection_instance_id") for x in routes})!=1:
        raise ValueError("gateway requests were not handled on one connection instance")
    gateway_connection_id=routes[0].get("connection_instance_id")
    opened=[x for x in gateway if x.get("type")=="gateway_connection_opened" and x.get("connection_instance_id")==gateway_connection_id]
    if len(opened)!=1:
        raise ValueError("route connection does not have exactly one gateway connection-open event")
    wire_by_id={x["experiment_id"]:x for x in wire}
    for row in client:
        packet=wire_by_id[row["experiment_id"]]
        if packet.get("authority","").lower()!=row.get("authority","").lower():
            raise ValueError(f"wire authority mismatch for {row['experiment_id']}")
        if packet.get("stream_id")!=row.get("stream_id"):
            raise ValueError(f"client/wire stream ID mismatch for {row['experiment_id']}")
        endpoint=f"{packet.get('client_ip')}:{packet.get('client_port')}"
        if opened[0].get("remote_addr")!=endpoint:
            raise ValueError("gateway connection-open endpoint does not match decrypted wire endpoint")
    backend_by_id={}
    wanted=set(ids)
    for event in backends:
        if event.get("type")=="backend_request_received" and event.get("experiment_id") in wanted:
            backend_by_id.setdefault(event.get("experiment_id"),[]).append(event.get("tenant"))
    if set(backend_by_id)!=set(ids) or any(len(v)!=1 for v in backend_by_id.values()):
        raise ValueError("backend receipts are missing or duplicated")
    route_by_id={x["experiment_id"]:x for x in routes}
    client_by_id={x["experiment_id"]:x for x in client}
    wrong=[]
    latencies=[]
    for rid in ids:
        c=client_by_id[rid]; r=route_by_id[rid]; actual=backend_by_id[rid][0]
        expected=c["expected_tenant"]
        if c.get("response_tenant")!=actual or r.get("selected_tenant")!=actual:
            raise ValueError(f"client, gateway and backend disagree for {rid}")
        if mode=="safe" and (actual!=expected or r.get("selected_tenant")!=expected):
            raise ValueError(f"safe run misrouted {rid}: expected {expected}, got {actual}")
        if mode=="fault" and actual!="tenant-a":
            raise ValueError(f"fault run did not pin {rid} to leader tenant A: got {actual}")
        if actual!=expected: wrong.append(rid)
        latencies.append(float(c["latency_ms"]))
    if mode=="fault" and len(wrong)!=9*requests_per_tenant:
        raise ValueError(f"fault run wrong-tenant count mismatch: expected {9*requests_per_tenant}, got {len(wrong)}")
    return {"mode":mode,"requested_concurrency":concurrency,"observed_peak_concurrency":next(iter(peaks)),"tenants":10,
        "requests_per_tenant":requests_per_tenant,"total_requests":expected_count,
        "wrong_tenant_requests":len(wrong),"wrong_tenant_request_ids":wrong,
        "unique_http3_streams":len({x["stream_id"] for x in wire}),
        "one_quic_connection":True,"one_gateway_connection":True,
        "latency_ms":{"p50":percentile(latencies,.50),"p95":percentile(latencies,.95),
                      "p99":percentile(latencies,.99),"max":round(max(latencies),3)}} 

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--client",type=Path,required=True);ap.add_argument("--wire",type=Path,required=True)
    ap.add_argument("--gateway",type=Path,required=True);ap.add_argument("--backends",type=Path,nargs="+",required=True)
    ap.add_argument("--mode",choices=["safe","fault"],required=True)
    ap.add_argument("--concurrency",type=int,required=True)
    ap.add_argument("--requests-per-tenant",type=int,default=3)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    result=evaluate(read(a.client),read(a.wire),read(a.gateway),
        [e for path in a.backends for e in read(path)],a.mode,a.concurrency,a.requests_per_tenant)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
