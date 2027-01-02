"""Conservative qlog adapter for explicit QUIC CID and path-lifecycle evidence."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

def _parts(row: Any) -> tuple[str, dict]:
    if isinstance(row,list) and len(row)>=2:
        return str(row[1]), row[2] if len(row)>2 and isinstance(row[2],dict) else {}
    if isinstance(row,dict):
        data=row.get("data",{})
        return str(row.get("name") or row.get("event") or ""), data if isinstance(data,dict) else {}
    return "",{}

def parse_qlog_text(content: str, source_path: str="qlog") -> list[dict[str,Any]]:
    """Accept qlog JSON documents and RFC-style JSON text sequence files."""
    stripped=content.strip()
    if not stripped: raise ValueError("qlog input is empty")
    try:
        document=json.loads(stripped)
        if isinstance(document,dict) and "traces" in document:
            return parse_qlog(document,source_path)
    except json.JSONDecodeError:
        pass
    records=[]
    for part in stripped.replace("\x1e","\n").splitlines():
        part=part.strip()
        if part: records.append(json.loads(part))
    events=[]; common={}
    for record in records:
        if isinstance(record,list) or (isinstance(record,dict) and ("name" in record or "event" in record)):
            events.append(record)
        elif isinstance(record,dict) and isinstance(record.get("trace"),dict):
            trace=record["trace"]
            if isinstance(trace.get("common_fields"),dict): common=trace["common_fields"]
        elif isinstance(record,dict) and isinstance(record.get("events"),list):
            events.extend(record["events"])
    if not events: raise ValueError("qlog JSON-SEQ contains no recognized event records")
    return parse_qlog({"traces":[{"common_fields":common,"events":events}]},source_path)

def parse_qlog(document: dict[str,Any], source_path: str="qlog") -> list[dict[str,Any]]:
    traces=document.get("traces")
    if not isinstance(traces,list): raise ValueError("qlog document must contain a traces array")
    out=[]
    for ti,trace in enumerate(traces):
        if not isinstance(trace,dict): continue
        common=trace.get("common_fields",{}) if isinstance(trace.get("common_fields"),dict) else {}
        odcid=common.get("ODCID") or common.get("original_destination_connection_id")
        for seq,row in enumerate(trace.get("events",[])):
            name,data=_parts(row); event=name.lower()
            base={"trace_index":ti,"source_sequence":seq,"original_connection_id":odcid,"explicit_event":name,"source":source_path}
            if any(token in event for token in ("connection_id_updated","connection_id_issued","new_connection_id")):
                old=data.get("old_connection_id") or data.get("retired_connection_id")
                new=data.get("new_connection_id") or data.get("connection_id")
                if new: out.append({"type":"qlog_cid_rotation_observed",**base,"old_connection_id":old,"new_connection_id":new})
            if "connection_migration" in event or "path_migration" in event:
                old=data.get("old_remote") or data.get("old_path") or data.get("old_address")
                new=data.get("new_remote") or data.get("new_path") or data.get("new_address")
                if old and new: out.append({"type":"qlog_path_migration_observed",**base,"old_path":old,"new_path":new})
            if "path_validation" in event:
                out.append({"type":"qlog_path_validation_observed",**base,"data":data})
            for frame in data.get("frames",[]) if isinstance(data.get("frames"),list) else []:
                if not isinstance(frame,dict): continue
                kind=frame.get("frame_type")
                if kind=="new_connection_id":
                    out.append({"type":"qlog_new_connection_id",**base,"connection_id":frame.get("connection_id"),"sequence_number":frame.get("sequence_number"),"retire_prior_to":frame.get("retire_prior_to")})
                elif kind=="retire_connection_id":
                    out.append({"type":"qlog_retire_connection_id",**base,"sequence_number":frame.get("sequence_number")})
                elif kind in ("path_challenge","path_response"):
                    out.append({"type":f"qlog_{kind}",**base,"token":frame.get("data")})
    return out

def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("qlog",type=Path)
    ap.add_argument("--output",type=Path)
    args=ap.parse_args()
    rows=parse_qlog_text(args.qlog.read_text(encoding="utf-8"),str(args.qlog))
    rendered="".join(json.dumps(x,sort_keys=True)+"\n" for x in rows)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(rendered,encoding="utf-8")
    else: print(rendered,end="")
    print(json.dumps({"lifecycle_events":len(rows),"explicit_only":True},sort_keys=True))
    return 0

if __name__=="__main__": raise SystemExit(main())
