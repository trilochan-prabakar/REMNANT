"""Independent aioquic client adapter for same-connection multi-authority routing."""
from __future__ import annotations
import argparse, asyncio, json
from pathlib import Path
from aioquic.asyncio import QuicConnectionProtocol, connect
from aioquic.h3.connection import H3_ALPN, H3Connection
from aioquic.h3.events import DataReceived, HeadersReceived
from aioquic.quic.configuration import QuicConfiguration

class H3ProbeProtocol(QuicConnectionProtocol):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.http=H3Connection(self._quic)
        self.events=asyncio.Queue()
    def quic_event_received(self,event):
        for item in self.http.handle_event(event):
            self.events.put_nowait(item)
    async def get(self,authority,experiment_id):
        stream_id=self._quic.get_next_available_stream_id()
        path=f"/probe?qb_id={experiment_id}"
        self.http.send_headers(stream_id,[(b":method",b"GET"),(b":scheme",b"https"),(b":authority",authority.encode()),(b":path",path.encode()),(b"cache-control",b"no-store")])
        self.http.send_data(stream_id,b"",end_stream=True)
        self.transmit()
        headers=[]; body=bytearray(); ended=False
        while not ended:
            event=await asyncio.wait_for(self.events.get(),timeout=10)
            if getattr(event,"stream_id",None)!=stream_id: continue
            if isinstance(event,HeadersReceived):
                headers.extend(event.headers); ended=event.stream_ended
            elif isinstance(event,DataReceived):
                body.extend(event.data); ended=event.stream_ended
        status=next((v.decode() for k,v in headers if k==b":status"),"")
        if status!="200": raise RuntimeError(f"{experiment_id}: HTTP status {status}")
        return json.loads(body.decode())

async def run(args):
    tenants=[f"tenant-{chr(97+i)}" for i in range(args.tenant_count)]
    config=QuicConfiguration(is_client=True,alpn_protocols=H3_ALPN,server_name="tenant-a.lab.test")
    config.load_verify_locations(cafile=str(args.cert))
    with args.keylog.open("w",encoding="utf-8") as keylog:
        config.secrets_log_file=keylog
        records=[]
        async with connect("127.0.0.1",args.port,configuration=config,create_protocol=H3ProbeProtocol) as client:
            for tenant in tenants:
                exp=f"QBT-{args.run_label}-{tenant.upper()}-0001"
                body=await client.get(f"{tenant}.lab.test:{args.port}",exp)
                if body.get("experiment_id")!=exp or (not args.allow_wrong_tenant and body.get("tenant")!=tenant):
                    raise RuntimeError(f"wrong tenant response for {exp}: {body}")
                records.append({"type":"independent_client_request","experiment_id":exp,"authority":f"{tenant}.lab.test:{args.port}","expected_tenant":tenant,"response_tenant":body.get("tenant"),"protocol":"h3","connection_scope":"same_aioquic_connection"})
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in records),encoding="utf-8")
        print(json.dumps({"client":"aioquic","protocol":"h3","requests":len(records),"same_connection":True,"tenant_count":args.tenant_count},sort_keys=True))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--port",type=int,default=8443)
    ap.add_argument("--cert",type=Path,required=True)
    ap.add_argument("--keylog",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--tenant-count",type=int,default=2,choices=[2,3,5,10])
    ap.add_argument("--run-label",default="AIOQUIC")
    ap.add_argument("--allow-wrong-tenant",action="store_true")
    asyncio.run(run(ap.parse_args()))

if __name__=="__main__": main()
