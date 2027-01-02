"""Concurrent same-connection HTTP/3 tenant-isolation stress probe."""
from __future__ import annotations
import argparse, asyncio, json, time
from pathlib import Path
from aioquic.asyncio import QuicConnectionProtocol, connect
from aioquic.h3.connection import H3_ALPN, H3Connection
from aioquic.h3.events import DataReceived, HeadersReceived
from aioquic.quic.configuration import QuicConfiguration

class H3ProbeProtocol(QuicConnectionProtocol):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.http=H3Connection(self._quic)
        self.stream_queues: dict[int, asyncio.Queue] = {}
    def quic_event_received(self,event):
        for item in self.http.handle_event(event):
            stream_id=getattr(item,"stream_id",None)
            queue=self.stream_queues.get(stream_id)
            if queue is not None:
                queue.put_nowait(item)
    async def get(self,authority:str,experiment_id:str,expected_tenant:str,concurrency:int,kind:str):
        stream_id=self._quic.get_next_available_stream_id()
        queue=asyncio.Queue()
        self.stream_queues[stream_id]=queue
        path=f"/probe?qb_id={experiment_id}"
        started=time.perf_counter_ns()
        self.http.send_headers(stream_id,[(b":method",b"GET"),(b":scheme",b"https"),(b":authority",authority.encode()),(b":path",path.encode()),(b"cache-control",b"no-store")])
        self.http.send_data(stream_id,b"",end_stream=True)
        self.transmit()
        headers=[]; body=bytearray(); ended=False
        try:
            while not ended:
                item=await asyncio.wait_for(queue.get(),timeout=20)
                if isinstance(item,HeadersReceived):
                    headers.extend(item.headers); ended=item.stream_ended
                elif isinstance(item,DataReceived):
                    body.extend(item.data); ended=item.stream_ended
            status=next((v.decode() for k,v in headers if k==b":status"),"")
            if status!="200": raise RuntimeError(f"{experiment_id}: HTTP status {status}")
            decoded=json.loads(body.decode())
            elapsed=(time.perf_counter_ns()-started)/1_000_000
            if decoded.get("experiment_id")!=experiment_id:
                raise RuntimeError(f"{experiment_id}: response ID mismatch: {decoded}")
            return {"type":"stress_client_request","experiment_id":experiment_id,
                "authority":authority,"expected_tenant":expected_tenant,
                "response_tenant":decoded.get("tenant"),"protocol":"h3",
                "connection_scope":"one_quic_connection","stream_id":stream_id,
                "request_kind":kind,"requested_concurrency":concurrency,
                "latency_ms":round(elapsed,3)}
        finally:
            self.stream_queues.pop(stream_id,None)

async def run(args):
    tenants=[f"tenant-{chr(97+i)}" for i in range(args.tenant_count)]
    config=QuicConfiguration(is_client=True,alpn_protocols=H3_ALPN,server_name="tenant-a.lab.test")
    config.load_verify_locations(cafile=str(args.cert))
    args.keylog.parent.mkdir(parents=True,exist_ok=True)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    semaphore=asyncio.Semaphore(args.concurrency)
    with args.keylog.open("w",encoding="utf-8") as keylog:
        config.secrets_log_file=keylog
        async with connect(args.host,args.port,configuration=config,create_protocol=H3ProbeProtocol) as client:
            # Establish the connection and a known tenant-A leader before the
            # concurrent follower wave. This makes the injected connection-
            # scoped fault deterministic rather than scheduler-dependent.
            leader_id=f"QBT-P7-{args.run_label}-LEADER-0001"
            leader=await client.get(f"tenant-a.lab.test:{args.port}",leader_id,"tenant-a",args.concurrency,"leader")
            active=0
            peak=0
            async def one(tenant,index):
                nonlocal active,peak
                async with semaphore:
                    active+=1
                    peak=max(peak,active)
                    try:
                        exp=f"QBT-P6-{args.run_label}-{tenant.upper()}-{index:04d}"
                        return await client.get(f"{tenant}.lab.test:{args.port}",exp,tenant,args.concurrency,"concurrent-follower")
                    finally:
                        active-=1
            tasks=[one(tenant,index) for tenant in tenants for index in range(1,args.requests_per_tenant+1)]
            followers=await asyncio.gather(*tasks)
    records=[leader,*followers]
    for row in records:
        row["observed_peak_concurrency"]=peak
    args.output.write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in records),encoding="utf-8")
    mismatches=sum(x["response_tenant"]!=x["expected_tenant"] for x in records)
    print(json.dumps({"client":"aioquic","protocol":"h3","requests":len(records),
        "concurrency":args.concurrency,"observed_peak_concurrency":peak,"tenant_count":args.tenant_count,
        "requests_per_tenant":args.requests_per_tenant,"wrong_tenant_responses":mismatches,
        "one_quic_connection":True},sort_keys=True))
    if mismatches and not args.allow_wrong_tenant:
        raise SystemExit(f"observed {mismatches} wrong-tenant responses")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--host",default="127.0.0.1")
    ap.add_argument("--port",type=int,default=8443)
    ap.add_argument("--cert",type=Path,required=True)
    ap.add_argument("--keylog",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--tenant-count",type=int,default=10,choices=[2,3,5,10])
    ap.add_argument("--requests-per-tenant",type=int,default=3)
    ap.add_argument("--concurrency",type=int,default=10)
    ap.add_argument("--run-label",required=True)
    ap.add_argument("--allow-wrong-tenant",action="store_true")
    args=ap.parse_args()
    if args.requests_per_tenant<1 or args.concurrency<1: ap.error("requests-per-tenant and concurrency must be positive")
    asyncio.run(run(args))

if __name__=="__main__": main()
