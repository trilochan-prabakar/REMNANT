"""Extract HTTP/3 request authority, path, stream and QUIC tuple from PCAPNG.

Requires TShark built with QUIC and HTTP/3 dissectors and a TLS key log created
by the controlled Chromium probe. It fails if the required fields are absent.
"""
from __future__ import annotations
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

FIELDS = [
    "ip.src", "ipv6.src", "udp.srcport", "ip.dst", "ipv6.dst", "udp.dstport",
    "quic.dcid", "quic.scid", "quic.stream.stream_id", "http3.headers.authority",
    "http3.headers.path",
]

def first(value: str) -> str:
    return value.split(",")[0].strip() if value else ""

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pcap", type=Path, required=True)
    parser.add_argument("--keylog", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("out/wire.jsonl"))
    parser.add_argument("--port", type=int, default=8443)
    args = parser.parse_args()
    if not args.pcap.is_file() or not args.keylog.is_file():
        raise SystemExit("capture and TLS keylog must both exist")
    command = [
        "tshark", "-r", str(args.pcap), "-d", f"udp.port=={args.port},quic", "-o", f"tls.keylog_file:{args.keylog}",
        "-Y", "http3.headers.authority && http3.headers.path && quic.stream.stream_id && http3.headers.method == \"GET\"",
        "-T", "fields", "-E", "separator=\t", "-E", "occurrence=a",
    ]
    for field in FIELDS:
        command.extend(["-e", field])
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(exc.stderr or "")
        sys.stderr.write(exc.stdout or "")
        raise
    events = []
    for line in result.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) != len(FIELDS):
            continue
        row = dict(zip(FIELDS, parts))
        src = first(row["ip.src"] or row["ipv6.src"])
        dst = first(row["ip.dst"] or row["ipv6.dst"])
        sport, dport = first(row["udp.srcport"]), first(row["udp.dstport"])
        authority, path = first(row["http3.headers.authority"]), first(row["http3.headers.path"])
        match = re.search(r"(?:[?&])qb_id=([A-Za-z0-9-]+)", path)
        stream_ids = [int(value) for value in row["quic.stream.stream_id"].split(",") if value.strip().isdigit()]
        # Client-initiated bidirectional HTTP/3 request streams have QUIC IDs
        # congruent to 0 modulo 4. Unidirectional control/QPACK streams are
        # excluded, even if they share a packet with request headers.
        request_streams = [value for value in stream_ids if value % 4 == 0]
        if not match or not all((src, dst, sport, dport, authority)) or not request_streams:
            continue
        endpoints = sorted([f"{src}:{sport}", f"{dst}:{dport}"])
        events.append({
            "type": "wire_http3_request",
            "experiment_id": match.group(1),
            "authority": authority,
            "connection_id": "<->".join(endpoints),
            "connection_id_aliases": [first(row["quic.dcid"]), first(row["quic.scid"])],
            "stream_id": request_streams[-1],
            "remote_ip": dst,
            "remote_port": int(dport),
            "client_ip": src,
            "client_port": int(sport),
        })
    # A request may appear in multiple decrypted packet records. Keep one
    # observation per experiment ID + stream ID, retaining deterministic order.
    unique = {}
    for event in events:
        unique[(event["experiment_id"], event["stream_id"])] = event
    output = sorted(unique.values(), key=lambda e: (e["experiment_id"], e["stream_id"]))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(e, sort_keys=True) + "\n" for e in output), encoding="utf-8")
    print(json.dumps({"decrypted_http3_requests": len(output), "experiments": [e["experiment_id"] for e in output]}, sort_keys=True))
    return 0 if output else 4

if __name__ == "__main__":
    raise SystemExit(main())
