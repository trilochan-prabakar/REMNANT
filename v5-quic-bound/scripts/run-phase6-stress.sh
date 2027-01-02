#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/out/phase6"
mkdir -p "$OUT"
chmod 700 "$OUT"
PIDS=(); GATEWAY_PID=""; CAPTURE_PID=""
cleanup(){
  for pid in "$CAPTURE_PID" "$GATEWAY_PID" "${PIDS[@]}"; do
    [[ -n "$pid" ]] && { sudo kill "$pid" 2>/dev/null || kill "$pid" 2>/dev/null || true; }
  done
}
stop_capture(){ if [[ -n "$CAPTURE_PID" ]]; then sudo kill "$CAPTURE_PID" 2>/dev/null || true; wait "$CAPTURE_PID" 2>/dev/null || true; CAPTURE_PID=""; fi; }
stop_gateway(){ if [[ -n "$GATEWAY_PID" ]]; then kill "$GATEWAY_PID" 2>/dev/null || true; wait "$GATEWAY_PID" 2>/dev/null || true; GATEWAY_PID=""; sleep .5; fi; }
trap cleanup EXIT INT TERM
bash "$ROOT/scripts/generate-multi-tenant-cert.sh"
sudo install -m 0644 "$ROOT/certs/multi.pem" /usr/local/share/ca-certificates/quic-bound-phase6.crt
sudo update-ca-certificates
certutil -A -d "sql:$HOME/.pki/nssdb" -n "QUIC-BOUND Phase 6 CA" -t "C,," -i "$ROOT/certs/multi.pem"
(cd "$ROOT/backend-go" && go build -o "$OUT/backend" .)
(cd "$ROOT/gateway-go" && go build -o "$OUT/gateway" .)
for i in {0..9}; do
  letter=$(printf "\\$(printf '%03o' $((97+i)))")
  tenant="tenant-$letter"
  "$OUT/backend" -tenant "$tenant" -listen "127.0.0.1:$((9101+i))" -events "$OUT/backend-$tenant.jsonl" >"$OUT/backend-$tenant.log" 2>&1 &
  PIDS+=("$!")
done
for i in {0..9}; do
  port=$((9101+i)); ready=0
  for attempt in {1..50}; do
    if curl -fsS "http://127.0.0.1:$port/healthz" >/dev/null; then ready=1; break; fi
    sleep .1
  done
  [[ "$ready" == "1" ]] || { echo "backend $port did not become ready" >&2; exit 1; }
done
run_trial(){
  mode="$1"; concurrency="$2"
  label="${mode^^}-C$((concurrency))"
  trial="$OUT/$label"; mkdir -p "$trial"; chmod 700 "$trial"
  "$OUT/gateway" -listen :8443 -cert "$ROOT/certs/multi.pem" -key "$ROOT/certs/multi-key.pem" \
    -tenant-map "$ROOT/config/tenants-10.example.json" \
    -routing "$([[ "$mode" == "fault" ]] && echo connection-scoped-fault || echo per-request-authority)" \
    -events "$trial/gateway.jsonl" >"$trial/gateway.log" 2>&1 &
  GATEWAY_PID=$!
  ready=0
  for attempt in {1..50}; do
    if curl -kfsS --resolve tenant-a.lab.test:8443:127.0.0.1 https://tenant-a.lab.test:8443/healthz >/dev/null; then ready=1; break; fi
    sleep .1
  done
  [[ "$ready" == "1" ]] || { cat "$trial/gateway.log" >&2; exit 1; }
  sudo tcpdump -i lo -U -w "$trial/traffic.pcapng" 'udp port 8443' >/dev/null 2>&1 &
  CAPTURE_PID=$!
  sleep .5
  python "$ROOT/browser/aioquic_stress_probe.py" --port 8443 --tenant-count 10 \
    --requests-per-tenant 3 --concurrency "$concurrency" --run-label "$label" \
    --cert "$ROOT/certs/multi.pem" --keylog "$trial/keylog.txt" --output "$trial/client.jsonl" \
    $([[ "$mode" == "fault" ]] && echo --allow-wrong-tenant)
  sleep .75
  stop_capture
  stop_gateway
  python "$ROOT/browser/capture_wire.py" --port 8443 --pcap "$trial/traffic.pcapng" \
    --keylog "$trial/keylog.txt" --output "$trial/wire.jsonl"
  args=()
  for letter in {a..j}; do args+=( "$OUT/backend-tenant-$letter.jsonl" ); done
  PYTHONPATH="$ROOT/analysis-python" python "$ROOT/analysis-python/quic_bound/stress.py" \
    --client "$trial/client.jsonl" --wire "$trial/wire.jsonl" --gateway "$trial/gateway.jsonl" \
    --backends "${args[@]}" --mode "$mode" --concurrency "$concurrency" \
    --requests-per-tenant 3 --output "$trial/summary.json"
}
for concurrency in 1 10 25; do
  run_trial safe "$concurrency"
  run_trial fault "$concurrency"
done
python - "$OUT" <<'PY'
import json,sys
from pathlib import Path
out=Path(sys.argv[1]); rows=[]
for path in sorted(out.glob("*/summary.json")):
    rows.append(json.loads(path.read_text(encoding="utf-8")))
if len(rows)!=6: raise SystemExit(f"expected six stress trial summaries, got {len(rows)}")
for c in (1,10,25):
    safe=next(x for x in rows if x["mode"]=="safe" and x["requested_concurrency"]==c)
    fault=next(x for x in rows if x["mode"]=="fault" and x["requested_concurrency"]==c)
    if safe["wrong_tenant_requests"]!=0 or fault["wrong_tenant_requests"]!=27:
        raise SystemExit(f"unexpected safe/fault result at concurrency {c}")
print(json.dumps({"phase":6,"trials":len(rows),"concurrency_levels":[1,10,25],
 "safe_wrong_tenant_total":sum(x["wrong_tenant_requests"] for x in rows if x["mode"]=="safe"),
 "fault_wrong_tenant_total":sum(x["wrong_tenant_requests"] for x in rows if x["mode"]=="fault"),
 "status":"PASS"},sort_keys=True))
PY
