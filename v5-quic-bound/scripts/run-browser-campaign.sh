#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO_ROOT="$(cd "$ROOT/.." && pwd)"
mkdir -p "$ROOT/out"
chmod 700 "$ROOT/out"
cleanup() {
  for pid in "${CAPTURE_PID:-}" "${GATEWAY_PID:-}" "${TENANT_A_PID:-}" "${TENANT_B_PID:-}"; do
    if [[ -n "$pid" ]]; then sudo kill "$pid" 2>/dev/null || kill "$pid" 2>/dev/null || true; fi
  done
}
trap cleanup EXIT INT TERM
command -v go >/dev/null
command -v tcpdump >/dev/null
command -v tshark >/dev/null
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
"$ROOT/out/http3-gateway" -listen :8443 -cert "$ROOT/certs/lab.pem" -key "$ROOT/certs/lab-key.pem" \
  -tenant-a http://127.0.0.1:9001 -tenant-b http://127.0.0.1:9002 \
  -routing per-request-authority -events "$ROOT/out/gateway.jsonl" >"$ROOT/out/gateway.log" 2>&1 &
GATEWAY_PID=$!
sleep 1
if ! kill -0 "$GATEWAY_PID" 2>/dev/null; then cat "$ROOT/out/gateway.log" >&2; exit 1; fi
sudo tcpdump -i lo -U -w "$ROOT/out/phase0.pcapng" 'udp port 8443' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python -m pip install -r "$ROOT/browser/requirements.txt"
python -m playwright install --with-deps chromium
python "$ROOT/browser/browser_probe.py" --output "$ROOT/out/browser.jsonl" --netlog "$ROOT/out/chromium-netlog.json" --keylog "$ROOT/out/chromium-keylog.txt"
sleep 1
sudo kill "$CAPTURE_PID" 2>/dev/null || true
wait "$CAPTURE_PID" 2>/dev/null || true
CAPTURE_PID=""
python "$ROOT/browser/capture_wire.py" --pcap "$ROOT/out/phase0.pcapng" --keylog "$ROOT/out/chromium-keylog.txt" --output "$ROOT/out/wire.jsonl"
PYTHONPATH="$ROOT/analysis-python" python -m quic_bound.collect --output "$ROOT/out/evidence.jsonl" \
  "$ROOT/out/browser.jsonl" "$ROOT/out/gateway.jsonl" "$ROOT/out/tenant-a.jsonl" "$ROOT/out/tenant-b.jsonl" "$ROOT/out/wire.jsonl"
PYTHONPATH="$ROOT/analysis-python" python -m quic_bound.oracle "$ROOT/out/evidence.jsonl" --output "$ROOT/out/decisions.jsonl"
python - "$ROOT/out/decisions.jsonl" <<'PY'
import json, sys
rows=[json.loads(line) for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
target=[row for row in rows if row["request_id"]=="QBT-TENANT-B-0001"]
if len(target)!=1 or target[0]["outcome"]!="SAFE":
    raise SystemExit(f"Phase 0 cross-origin reuse acceptance failed: {target}")
print("Phase 0 cross-origin HTTP/3 reuse and tenant-isolation acceptance passed.")
PY
