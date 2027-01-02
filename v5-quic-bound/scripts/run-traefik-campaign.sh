#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/out/traefik"
mkdir -p "$OUT"
chmod 700 "$OUT"
PID_A=""
PID_B=""
CAPTURE_PID=""
cleanup(){
  docker rm -f qb-traefik >/dev/null 2>&1 || true
  for pid in "$CAPTURE_PID" "$PID_A" "$PID_B"; do
    if [[ -n "$pid" ]]; then sudo kill "$pid" 2>/dev/null || kill "$pid" 2>/dev/null || true; fi
  done
}
stop_capture(){
  if [[ -n "$CAPTURE_PID" ]]; then sudo kill "$CAPTURE_PID" 2>/dev/null || true; wait "$CAPTURE_PID" 2>/dev/null || true; CAPTURE_PID=""; fi
}
trap cleanup EXIT INT TERM
(cd "$ROOT/backend-go" && go build -o "$OUT/backend" .)
"$OUT/backend" -tenant tenant-a -listen 127.0.0.1:9001 -events "$OUT/tenant-a.jsonl" >"$OUT/tenant-a.log" 2>&1 &
PID_A=$!
"$OUT/backend" -tenant tenant-b -listen 127.0.0.1:9002 -events "$OUT/tenant-b.jsonl" >"$OUT/tenant-b.log" 2>&1 &
PID_B=$!
sleep 1
cat > "$OUT/traefik.yml" <<'STATIC'
entryPoints:
  websecure:
    address: ":8445"
    http3:
      advertisedPort: 8445
providers:
  file:
    filename: /etc/traefik/dynamic.yml
    watch: false
log:
  level: INFO
accessLog:
  filePath: /logs/access.json
  format: json
STATIC
cat > "$OUT/dynamic.yml" <<'DYNAMIC'
http:
  routers:
    tenant-a:
      rule: 'Host("tenant-a.lab.test")'
      entryPoints: [websecure]
      tls: {}
      middlewares: [cors]
      service: tenant-a
    tenant-b:
      rule: 'Host("tenant-b.lab.test")'
      entryPoints: [websecure]
      tls: {}
      middlewares: [cors]
      service: tenant-b
  middlewares:
    cors:
      headers:
        accessControlAllowOriginList: ["*"]
        accessControlAllowMethods: ["GET", "OPTIONS"]
        accessControlAllowHeaders: ["*"]
        addVaryHeader: true
  services:
    tenant-a:
      loadBalancer:
        servers:
          - url: "http://127.0.0.1:9001"
    tenant-b:
      loadBalancer:
        servers:
          - url: "http://127.0.0.1:9002"
tls:
  certificates:
    - certFile: /certs/lab.pem
      keyFile: /certs/lab-key.pem
DYNAMIC
docker run -d --name qb-traefik --user 0:0 --network host \
  -v "$OUT/traefik.yml:/etc/traefik/traefik.yml:ro" \
  -v "$OUT/dynamic.yml:/etc/traefik/dynamic.yml:ro" \
  -v "$ROOT/certs:/certs:ro" -v "$OUT:/logs" \
  traefik:v3.3.6 --configFile=/etc/traefik/traefik.yml >/dev/null
READY=0
for i in $(seq 1 40); do
  if curl -kfsS --resolve tenant-a.lab.test:8445:127.0.0.1 https://tenant-a.lab.test:8445/healthz >/dev/null; then READY=1; break; fi
  sleep 0.25
done
if [[ "$READY" != "1" ]]; then docker logs qb-traefik >&2 || true; exit 1; fi
sudo tcpdump -i lo -U -w "$OUT/traefik.pcapng" 'udp port 8445' >/dev/null 2>&1 &
CAPTURE_PID=$!
sleep 1
python "$ROOT/browser/browser_probe.py" --port 8445 --run-label TRAEFIK --allow-no-reuse \
  --output "$OUT/browser.jsonl" --netlog "$OUT/netlog.json" --keylog "$OUT/keylog.txt"
sleep 1
stop_capture
python "$ROOT/browser/capture_wire.py" --port 8445 --pcap "$OUT/traefik.pcapng" \
  --keylog "$OUT/keylog.txt" --output "$OUT/wire.jsonl"
docker logs qb-traefik > "$OUT/traefik.log" 2>&1 || true
docker rm -f qb-traefik >/dev/null
python - "$OUT/browser.jsonl" "$OUT/wire.jsonl" <<'PY'
import json,sys
browser=[json.loads(x) for x in open(sys.argv[1],encoding="utf-8") if x.strip()]
wire=[json.loads(x) for x in open(sys.argv[2],encoding="utf-8") if x.strip()]
requests=[x for x in browser if x.get("type")=="browser_request"]
if len(requests)!=2 or any(x.get("protocol")!="h3" or x.get("response_tenant")!=x.get("expected_tenant") for x in requests):
 raise SystemExit(f"Traefik HTTP/3 tenant routing failed: {requests}")
if len(wire)!=2: raise SystemExit(f"Traefik wire evidence incomplete: {wire}")
print("Traefik HTTP/3 tenant routing passed; connection reuse result retained as observed evidence.")
PY
