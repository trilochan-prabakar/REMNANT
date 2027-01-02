#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/out/multi-tenant"
mkdir -p "$OUT"
chmod 700 "$OUT"
PIDS=()
GATEWAY_PID=""
CAPTURE_PID=""
cleanup(){
  for pid in "$CAPTURE_PID" "$GATEWAY_PID" "${PIDS[@]}"; do
    [[ -n "$pid" ]] && { sudo kill "$pid" 2>/dev/null || kill "$pid" 2>/dev/null || true; }
  done
}
stop_capture(){ if [[ -n "$CAPTURE_PID" ]]; then sudo kill "$CAPTURE_PID" 2>/dev/null || true; wait "$CAPTURE_PID" 2>/dev/null || true; CAPTURE_PID=""; fi; }
trap cleanup EXIT INT TERM
bash "$ROOT/scripts/generate-multi-tenant-cert.sh"
sudo install -m 0644 "$ROOT/certs/multi.pem" /usr/local/share/ca-certificates/quic-bound-multi.crt
sudo update-ca-certificates
certutil -A -d "sql:$HOME/.pki/nssdb" -n "QUIC-BOUND Multi Tenant CA" -t "C,," -i "$ROOT/certs/multi.pem"
(cd "$ROOT/backend-go" && go build -o "$OUT/backend" .)
(cd "$ROOT/gateway-go" && go build -o "$OUT/gateway" .)
for i in {0..9}; do
  letter=$(printf "\\$(printf '%03o' $((97+i)))")
  tenant="tenant-$letter"
  "$OUT/backend" -tenant "$tenant" -listen "127.0.0.1:$((9101+i))" -events "$OUT/$tenant.jsonl" >"$OUT/$tenant.log" 2>&1 &
  PIDS+=("$!")
done
for i in {0..9}; do
  port=$((9101+i))
  for attempt in {1..40}; do
    if curl -fsS "http://127.0.0.1:$port/healthz" >/dev/null; then break; fi
    sleep .1
  done
done
"$OUT/gateway" -listen :8443 -cert "$ROOT/certs/multi.pem" -key "$ROOT/certs/multi-key.pem" -tenant-map "$ROOT/config/tenants-10.example.json" -events "$OUT/gateway.jsonl" >"$OUT/gateway.log" 2>&1 &
GATEWAY_PID=$!
sleep 1
if ! kill -0 "$GATEWAY_PID" 2>/dev/null; then cat "$OUT/gateway.log" >&2; exit 1; fi
sudo tcpdump -i lo -U -w "$OUT/tenants-10.pcapng" 'udp port 8443' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python "$ROOT/browser/aioquic_probe.py" --port 8443 --tenant-count 10 --cert "$ROOT/certs/multi.pem" --keylog "$OUT/aioquic-keylog.txt" --output "$OUT/aioquic-browser.jsonl"
sleep 1
stop_capture
kill "$GATEWAY_PID" 2>/dev/null || true
wait "$GATEWAY_PID" 2>/dev/null || true
GATEWAY_PID=""
python "$ROOT/browser/capture_wire.py" --pcap "$OUT/tenants-10.pcapng" --keylog "$OUT/aioquic-keylog.txt" --output "$OUT/wire.jsonl"
python - "$OUT/aioquic-browser.jsonl" "$OUT/wire.jsonl" "$OUT/gateway.jsonl" "$OUT" <<'PY'
import json,sys
browser=[json.loads(x) for x in open(sys.argv[1],encoding="utf-8") if x.strip()]
wire=[json.loads(x) for x in open(sys.argv[2],encoding="utf-8") if x.strip()]
gateway=[json.loads(x) for x in open(sys.argv[3],encoding="utf-8") if x.strip()]
if len(browser)!=10 or len(wire)!=10: raise SystemExit(f"expected 10 client and wire events, got {len(browser)} and {len(wire)}")
if len({x["connection_id"] for x in wire})!=1: raise SystemExit("the ten authorities did not share one observed QUIC path")
if {x["experiment_id"] for x in browser}!={x["experiment_id"] for x in wire}: raise SystemExit("client and wire request IDs differ")
routes=[x for x in gateway if x.get("type")=="gateway_route_selected"]
if len(routes)!=10 or any(x["expected_tenant"]!=x["selected_tenant"] for x in routes): raise SystemExit("multi-tenant gateway route evidence mismatch")
from pathlib import Path
out=Path(sys.argv[4])
for letter in "abcdefghij":
 tenant=f"tenant-{letter}"
 expected=f"QBT-AIOQUIC-{tenant.upper()}-0001"
 receipts=[json.loads(x) for x in open(out/f"{tenant}.jsonl",encoding="utf-8") if x.strip()]
 if not any(x.get("experiment_id")==expected and x.get("tenant")==tenant for x in receipts):
  raise SystemExit(f"backend receipt missing or wrong for {expected}")
print("Ten-tenant same-connection routing experiment passed with independent wire and backend corroboration.")
PY
# Repeat with the intentionally unsafe connection-scoped routing mode.
"$OUT/gateway" -listen :8443 -cert "$ROOT/certs/multi.pem" -key "$ROOT/certs/multi-key.pem" \
  -tenant-map "$ROOT/config/tenants-10.example.json" -routing connection-scoped-fault \
  -events "$OUT/gateway-fault.jsonl" >"$OUT/gateway-fault.log" 2>&1 &
GATEWAY_PID=$!
sleep 1
sudo tcpdump -i lo -U -w "$OUT/tenants-10-fault.pcapng" 'udp port 8443' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python "$ROOT/browser/aioquic_probe.py" --port 8443 --tenant-count 10 --run-label AIOQUIC-FAULT \
  --allow-wrong-tenant --cert "$ROOT/certs/multi.pem" --keylog "$OUT/aioquic-fault-keylog.txt" \
  --output "$OUT/aioquic-fault-browser.jsonl"
sleep 1
stop_capture
kill "$GATEWAY_PID" 2>/dev/null || true
wait "$GATEWAY_PID" 2>/dev/null || true
GATEWAY_PID=""
python "$ROOT/browser/capture_wire.py" --pcap "$OUT/tenants-10-fault.pcapng" \
  --keylog "$OUT/aioquic-fault-keylog.txt" --output "$OUT/wire-fault.jsonl"
python - "$OUT/aioquic-fault-browser.jsonl" "$OUT/wire-fault.jsonl" "$OUT/gateway-fault.jsonl" "$OUT" <<'PY'
import json,sys
from pathlib import Path
browser=[json.loads(x) for x in open(sys.argv[1],encoding="utf-8") if x.strip()]
wire=[json.loads(x) for x in open(sys.argv[2],encoding="utf-8") if x.strip()]
gateway=[json.loads(x) for x in open(sys.argv[3],encoding="utf-8") if x.strip()]
out=Path(sys.argv[4])
if len(browser)!=10 or len(wire)!=10: raise SystemExit("fault campaign did not produce ten client and wire events")
if len({x["connection_id"] for x in wire})!=1: raise SystemExit("fault requests did not share one QUIC path")
routes=[x for x in gateway if x.get("type")=="gateway_route_selected"]
if len(routes)!=10 or any(x.get("selected_tenant")!="tenant-a" for x in routes): raise SystemExit("connection-scoped fault did not pin all requests to tenant A")
for letter in "bcdefghij":
 tenant=f"tenant-{letter}"
 rid=f"QBT-AIOQUIC-FAULT-{tenant.upper()}-0001"
 receipts=[json.loads(x) for x in open(out/"tenant-a.jsonl",encoding="utf-8") if x.strip()]
 if not any(x.get("experiment_id")==rid and x.get("tenant")=="tenant-a" for x in receipts):
  raise SystemExit(f"wrong-tenant backend receipt missing for {rid}")
print("Ten-tenant injected fault passed: nine follower authorities were delivered to tenant A.")
PY
