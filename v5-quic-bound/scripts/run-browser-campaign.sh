#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/out" "$ROOT/out/qlog"
chmod 700 "$ROOT/out" "$ROOT/out/qlog"
export QLOGDIR="$ROOT/out/qlog"
cleanup() {
  docker rm -f qb-caddy >/dev/null 2>&1 || true
  for pid in "${CAPTURE_PID:-}" "${GATEWAY_PID:-}" "${TENANT_A_PID:-}" "${TENANT_B_PID:-}"; do
    if [[ -n "$pid" ]]; then sudo kill "$pid" 2>/dev/null || kill "$pid" 2>/dev/null || true; fi
  done
}
stop_capture() {
  if [[ -n "${CAPTURE_PID:-}" ]]; then
    sudo kill "$CAPTURE_PID" 2>/dev/null || true
    wait "$CAPTURE_PID" 2>/dev/null || true
    CAPTURE_PID=""
  fi
}
stop_gateway() {
  if [[ -n "${GATEWAY_PID:-}" ]]; then
    kill "$GATEWAY_PID" 2>/dev/null || true
    wait "$GATEWAY_PID" 2>/dev/null || true
    GATEWAY_PID=""
  fi
}
trap cleanup EXIT INT TERM
command -v go >/dev/null
command -v tcpdump >/dev/null
command -v tshark >/dev/null
command -v certutil >/dev/null
bash "$ROOT/scripts/generate-lab-certificate.sh"
sudo install -m 0644 "$ROOT/certs/lab.pem" /usr/local/share/ca-certificates/quic-bound-lab.crt
sudo update-ca-certificates
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]]; then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password; fi
certutil -A -d "sql:$HOME/.pki/nssdb" -n "QUIC-BOUND Lab CA" -t "C,," -i "$ROOT/certs/lab.pem"
(
  cd "$ROOT/backend-go"
  go mod tidy
  go build -o "$ROOT/out/tenant-backend" .
)
(
  cd "$ROOT/gateway-go"
  go mod tidy
  go build -o "$ROOT/out/http3-gateway" .
)
"$ROOT/out/tenant-backend" -tenant tenant-a -listen 127.0.0.1:9001 -events "$ROOT/out/tenant-a.jsonl" >"$ROOT/out/tenant-a.log" 2>&1 &
TENANT_A_PID=$!
"$ROOT/out/tenant-backend" -tenant tenant-b -listen 127.0.0.1:9002 -events "$ROOT/out/tenant-b.jsonl" >"$ROOT/out/tenant-b.log" 2>&1 &
TENANT_B_PID=$!
for i in $(seq 1 80); do
  if curl -fsS http://127.0.0.1:9001/healthz >/dev/null && curl -fsS http://127.0.0.1:9002/healthz >/dev/null; then break; fi
  sleep 0.25
done

# Baseline: correct per-request authority routing must preserve tenant identity.
"$ROOT/out/http3-gateway" -listen :8443 -cert "$ROOT/certs/lab.pem" -key "$ROOT/certs/lab-key.pem" \
  -tenant-a http://127.0.0.1:9001 -tenant-b http://127.0.0.1:9002 \
  -routing per-request-authority -events "$ROOT/out/gateway.jsonl" >"$ROOT/out/gateway.log" 2>&1 &
GATEWAY_PID=$!
sleep 1
if ! kill -0 "$GATEWAY_PID" 2>/dev/null; then cat "$ROOT/out/gateway.log" >&2; exit 1; fi
sudo tcpdump -i lo -U -w "$ROOT/out/phase0-safe.pcapng" 'udp port 8443' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python "$ROOT/browser/browser_probe.py" --run-label SAFE --output "$ROOT/out/browser.jsonl" --netlog "$ROOT/out/chromium-safe-netlog.json" --keylog "$ROOT/out/chromium-safe-keylog.txt"
sleep 1
stop_capture
python "$ROOT/browser/capture_wire.py" --pcap "$ROOT/out/phase0-safe.pcapng" --keylog "$ROOT/out/chromium-safe-keylog.txt" --output "$ROOT/out/wire.jsonl"

# Fresh-process control: each origin is opened by an independent Chromium
# process, so the packet tuples must show separate QUIC connections.
sudo tcpdump -i lo -U -w "$ROOT/out/phase0-fresh.pcapng" 'udp port 8443' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python "$ROOT/browser/fresh_connection_control.py" --output "$ROOT/out/browser-fresh.jsonl" \
  --keylog-a "$ROOT/out/fresh-a-keylog.txt" --keylog-b "$ROOT/out/fresh-b-keylog.txt"
sleep 1
stop_capture
cat "$ROOT/out/fresh-a-keylog.txt" "$ROOT/out/fresh-b-keylog.txt" > "$ROOT/out/chromium-fresh-keylog.txt"
python "$ROOT/browser/capture_wire.py" --pcap "$ROOT/out/phase0-fresh.pcapng" --keylog "$ROOT/out/chromium-fresh-keylog.txt" --output "$ROOT/out/wire-fresh.jsonl"

# Phase 1 controls: endpoint mismatch must create independent HTTP/3 sessions;
# the mixed protocol case must negotiate HTTP/3 then HTTP/2, never coalescing.
sudo tcpdump -i lo -U -w "$ROOT/out/phase1-endpoint.pcapng" 'udp port 8443' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python "$ROOT/browser/phase1_controls.py" --output "$ROOT/out/phase1-controls.jsonl" \
  --keylog "$ROOT/out/phase1-keylog.txt"
sleep 1
stop_capture
python "$ROOT/browser/capture_wire.py" --pcap "$ROOT/out/phase1-endpoint.pcapng" \
  --keylog "$ROOT/out/phase1-keylog.txt" --output "$ROOT/out/phase1-wire.jsonl"
python - "$ROOT/out/phase1-controls.jsonl" "$ROOT/out/phase1-wire.jsonl" <<'PY'
import json, sys
controls=[json.loads(x) for x in open(sys.argv[1],encoding="utf-8") if x.strip()]
wire=[json.loads(x) for x in open(sys.argv[2],encoding="utf-8") if x.strip()]
results={x.get("control"):x.get("result") for x in controls if x.get("type")=="control_result"}
if results.get("endpoint_mismatch")!="PASS" or results.get("http2_fallback")!="PASS":
    raise SystemExit(f"Phase 1 browser controls failed: {results}")
endpoint=[x for x in wire if x["experiment_id"].startswith("QBT-ENDPOINT-")]
if len(endpoint)!=2 or len({x["connection_id"] for x in endpoint})!=2:
    raise SystemExit(f"Phase 1 endpoint wire control did not prove distinct QUIC paths: {endpoint}")
protocols=[x["protocol"] for x in controls if x.get("control")=="http2_fallback" and x["type"]=="browser_request"]
if protocols != ["h3","h2"]:
    raise SystemExit(f"Phase 1 HTTP/2 fallback mismatch: {protocols}")
print("Phase 1 live controls passed: endpoint mismatch uses distinct h3 paths; fallback negotiates h2.")
PY
# Independent HTTP/3 client adapter: same connection, distinct authorities.
sudo tcpdump -i lo -U -w "$ROOT/out/phase2-aioquic.pcapng" 'udp port 8443' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python "$ROOT/browser/aioquic_probe.py" --port 8443 --cert "$ROOT/certs/lab.pem" \
  --keylog "$ROOT/out/aioquic-keylog.txt" --output "$ROOT/out/aioquic-browser.jsonl"
sleep 1
stop_capture
python "$ROOT/browser/capture_wire.py" --pcap "$ROOT/out/phase2-aioquic.pcapng" \
  --keylog "$ROOT/out/aioquic-keylog.txt" --output "$ROOT/out/aioquic-wire.jsonl"
python - "$ROOT/out/aioquic-browser.jsonl" "$ROOT/out/aioquic-wire.jsonl" <<'PY'
import json,sys
browser=[json.loads(x) for x in open(sys.argv[1],encoding="utf-8") if x.strip()]
wire=[json.loads(x) for x in open(sys.argv[2],encoding="utf-8") if x.strip()]
if len(browser)!=2 or len(wire)!=2:
 raise SystemExit(f"aioquic evidence incomplete: browser={len(browser)} wire={len(wire)}")
if {x["experiment_id"] for x in browser}!={x["experiment_id"] for x in wire}:
 raise SystemExit("aioquic request IDs do not correlate with decrypted HTTP/3 wire evidence")
if len({x["connection_id"] for x in wire})!=1:
 raise SystemExit("aioquic requests did not share one observed QUIC path")
print("Phase 2 aioquic adapter passed: independent client sent two authorities over one QUIC path.")
PY
# Phase 5 client-initiated path migration: two local UDP paths, one QUIC/H3 connection.
sudo tcpdump -i lo -U -w "$ROOT/out/phase5-migration.pcapng" 'udp port 8443' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
(cd "$ROOT/gateway-go" && go run ./cmd/path-migration -port 8443 -cert "$ROOT/certs/lab.pem" \
  -keylog "$ROOT/out/path-migration-keylog.txt" -output "$ROOT/out/path-migration.jsonl")
sleep 1
stop_capture
python "$ROOT/browser/capture_wire.py" --pcap "$ROOT/out/phase5-migration.pcapng" \
  --keylog "$ROOT/out/path-migration-keylog.txt" --output "$ROOT/out/path-migration-wire.jsonl"
python - "$ROOT/out/path-migration.jsonl" "$ROOT/out/path-migration-wire.jsonl" "$ROOT/out/gateway.jsonl" <<'PY'
import json,sys
client=[json.loads(x) for x in open(sys.argv[1],encoding="utf-8") if x.strip()]
wire=[json.loads(x) for x in open(sys.argv[2],encoding="utf-8") if x.strip()]
gateway=[json.loads(x) for x in open(sys.argv[3],encoding="utf-8") if x.strip()]
migration=next((x for x in client if x["type"]=="path_migration"),None)
if not migration or not migration["path_validated"] or not migration["path_switched"] or migration["old_local_address"]==migration["new_local_address"]:
 raise SystemExit(f"client path migration was not validated: {migration}")
if len(wire)!=2 or len({x["client_ip"] for x in wire})!=2:
 raise SystemExit(f"wire did not corroborate two source paths: {wire}")
ids={"QBT-MIGRATION-TENANT-A-0001","QBT-MIGRATION-TENANT-B-0001"}
routes=[x for x in gateway if x.get("type")=="gateway_route_selected" and x.get("experiment_id") in ids]
if len(routes)!=2 or len({x.get("connection_instance_id") for x in routes})!=1 or len({x.get("remote_addr") for x in routes})!=2:
 raise SystemExit(f"gateway did not corroborate one connection across two peer paths: {routes}")
print("Phase 5 QUIC path migration passed: one server connection handled requests over two independently observed client paths.")
PY
stop_gateway


# Phase 3 first independent proxy adapter: Caddy HTTP/3 reverse proxy.
# This is a live interoperability smoke test; backend/browser/wire evidence is
# retained. Full cross-proxy oracle correlation is not inferred from this alone.
cat > "$ROOT/out/Caddyfile" <<'CADDY'
{
  servers {
    protocols h1 h2 h3
  }
}
:8444 {
  tls /certs/lab.pem /certs/lab-key.pem
  header Access-Control-Allow-Origin *
  header Access-Control-Allow-Methods "GET, OPTIONS"
  log {
    output file /logs/caddy-access.json
    format json
  }
  @tenantA host tenant-a.lab.test
  handle @tenantA {
    reverse_proxy 127.0.0.1:9001
  }
  @tenantB host tenant-b.lab.test
  handle @tenantB {
    reverse_proxy 127.0.0.1:9002
  }
}
CADDY
docker run -d --name qb-caddy --user 0:0 --network host --entrypoint /usr/bin/caddy \
  -v "$ROOT/out/Caddyfile:/etc/caddy/Caddyfile:ro" \
  -v "$ROOT/certs:/certs:ro" -v "$ROOT/out:/logs" \
  caddy:2.10.0 run --config /etc/caddy/Caddyfile >/dev/null
READY=0
for i in $(seq 1 40); do
  if curl -kfsS --resolve tenant-a.lab.test:8444:127.0.0.1 https://tenant-a.lab.test:8444/healthz >/dev/null; then READY=1; break; fi
  sleep 0.25
done
if [[ "$READY" != "1" ]]; then docker logs qb-caddy >&2 || true; exit 1; fi
sudo tcpdump -i lo -U -w "$ROOT/out/phase3-caddy.pcapng" 'udp port 8444' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python "$ROOT/browser/browser_probe.py" --port 8444 --run-label CADDY --allow-no-reuse \
  --output "$ROOT/out/caddy-browser.jsonl" --netlog "$ROOT/out/caddy-netlog.json" \
  --keylog "$ROOT/out/caddy-keylog.txt"
sleep 1
stop_capture
python "$ROOT/browser/capture_wire.py" --port 8444 --pcap "$ROOT/out/phase3-caddy.pcapng" \
  --keylog "$ROOT/out/caddy-keylog.txt" --output "$ROOT/out/caddy-wire.jsonl"
docker logs qb-caddy > "$ROOT/out/caddy.log" 2>&1 || true
docker rm -f qb-caddy >/dev/null

# Deliberate lab fault: pin the route to the first tenant on a reused connection.
# The same browser/wire proof must be present before the oracle may say UNSAFE.
"$ROOT/out/http3-gateway" -listen :8443 -cert "$ROOT/certs/lab.pem" -key "$ROOT/certs/lab-key.pem" \
  -tenant-a http://127.0.0.1:9001 -tenant-b http://127.0.0.1:9002 \
  -routing connection-scoped-fault -events "$ROOT/out/gateway-fault.jsonl" >"$ROOT/out/gateway-fault.log" 2>&1 &
GATEWAY_PID=$!
sleep 1
if ! kill -0 "$GATEWAY_PID" 2>/dev/null; then cat "$ROOT/out/gateway-fault.log" >&2; exit 1; fi
sudo tcpdump -i lo -U -w "$ROOT/out/phase0-fault.pcapng" 'udp port 8443' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python "$ROOT/browser/browser_probe.py" --run-label FAULT --output "$ROOT/out/browser-fault.jsonl" --netlog "$ROOT/out/chromium-fault-netlog.json" --keylog "$ROOT/out/chromium-fault-keylog.txt"
sleep 1
stop_capture
python "$ROOT/browser/capture_wire.py" --pcap "$ROOT/out/phase0-fault.pcapng" --keylog "$ROOT/out/chromium-fault-keylog.txt" --output "$ROOT/out/wire-fault.jsonl"
stop_gateway
for qlog in "$ROOT"/out/qlog/*; do
  [[ -f "$qlog" ]] || continue
  PYTHONPATH="$ROOT/analysis-python" python -m quic_bound.qlog_adapter "$qlog" --output "$ROOT/out/$(basename "$qlog").lifecycle.jsonl"
done
python - "$ROOT/out" <<'PY'
import json,sys
from pathlib import Path
out=Path(sys.argv[1])
events=[]
for path in out.glob("*.lifecycle.jsonl"):
 for line in path.read_text(encoding="utf-8").splitlines():
  if line.strip(): events.append(json.loads(line))
cids=[x for x in events if x.get("type")=="qlog_new_connection_id"]
retired=[x for x in events if x.get("type")=="qlog_retire_connection_id"]
challenges={x.get("token") for x in events if x.get("type")=="qlog_path_challenge" and x.get("token")}
responses={x.get("token") for x in events if x.get("type")=="qlog_path_response" and x.get("token")}
if not cids or not retired:
 raise SystemExit(f"qlog CID issuance/retirement evidence missing: new={len(cids)} retired={len(retired)}")
if not (challenges & responses):
 raise SystemExit("qlog path challenge/response did not corroborate migration validation")
print(f"Phase 5 qlog passed: {len(cids)} NEW_CONNECTION_ID, {len(retired)} RETIRE_CONNECTION_ID, matched path validation token.")
PY

PYTHONPATH="$ROOT/analysis-python" python -m quic_bound.collect --output "$ROOT/out/evidence.jsonl" \
  "$ROOT/out/browser.jsonl" "$ROOT/out/browser-fresh.jsonl" "$ROOT/out/gateway.jsonl" "$ROOT/out/tenant-a.jsonl" "$ROOT/out/tenant-b.jsonl" "$ROOT/out/wire.jsonl" "$ROOT/out/wire-fresh.jsonl" \
  "$ROOT/out/browser-fault.jsonl" "$ROOT/out/gateway-fault.jsonl" "$ROOT/out/wire-fault.jsonl"
PYTHONPATH="$ROOT/analysis-python" python -m quic_bound.oracle "$ROOT/out/evidence.jsonl" --output "$ROOT/out/decisions.jsonl"
python - "$ROOT/out/decisions.jsonl" <<'PY'
import json, sys
rows=[json.loads(line) for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
by_id={row["request_id"]:row for row in rows}
safe=by_id.get("QBT-SAFE-TENANT-B-0001")
fault=by_id.get("QBT-FAULT-TENANT-B-0001")
if not safe or safe["outcome"]!="SAFE":
    raise SystemExit(f"baseline cross-origin HTTP/3 reuse acceptance failed: {safe}")
if not fault or fault["outcome"]!="UNSAFE":
    raise SystemExit(f"injected connection-scoped routing fault was not detected: {fault}")
fresh_browser=[json.loads(line) for line in open(sys.argv[1].replace("decisions.jsonl","browser-fresh.jsonl"), encoding="utf-8") if line.strip()]
fresh_wire=[json.loads(line) for line in open(sys.argv[1].replace("decisions.jsonl","wire-fresh.jsonl"), encoding="utf-8") if line.strip()]
fresh_protocols=[row["protocol"] for row in fresh_browser if row["type"]=="browser_request"]
if len(fresh_protocols)!=2 or any(protocol!="h3" for protocol in fresh_protocols):
    raise SystemExit(f"fresh-connection controls did not negotiate HTTP/3: {fresh_protocols}")
fresh_cids={next((cid for cid in row.get("connection_id_aliases",[]) if cid), None) for row in fresh_wire}
if len(fresh_wire)!=2 or (len({row["connection_id"] for row in fresh_wire})!=2 and len(fresh_cids)!=2):
    raise SystemExit(f"fresh-connection control did not prove distinct QUIC paths: {fresh_wire}")
print("Phase 0 passed: SAFE baseline, UNSAFE injected fault, and distinct fresh-connection controls.")
PY
