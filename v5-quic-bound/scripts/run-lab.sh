#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
command -v go >/dev/null || { echo "Go is required" >&2; exit 2; }
command -v openssl >/dev/null || { echo "OpenSSL is required" >&2; exit 2; }
mkdir -p "$ROOT/out"
"$ROOT/scripts/generate-lab-certificate.sh"
cleanup() { jobs -pr | xargs -r kill 2>/dev/null || true; }
trap cleanup EXIT INT TERM
(
  cd "$ROOT/backend-go"
  go run . -tenant tenant-a -listen 127.0.0.1:9001 -events "$ROOT/out/tenant-a.jsonl"
) &
(
  cd "$ROOT/backend-go"
  go run . -tenant tenant-b -listen 127.0.0.1:9002 -events "$ROOT/out/tenant-b.jsonl"
) &
for i in $(seq 1 40); do
  if curl -fsS http://127.0.0.1:9001/healthz >/dev/null && curl -fsS http://127.0.0.1:9002/healthz >/dev/null; then break; fi
  sleep 0.25
done
(
  cd "$ROOT/gateway-go"
  go run . -listen :8443 -cert "$ROOT/certs/lab.pem" -key "$ROOT/certs/lab-key.pem" \
    -tenant-a http://127.0.0.1:9001 -tenant-b http://127.0.0.1:9002 \
    -routing "${QB_ROUTING_MODE:-per-request-authority}" -events "$ROOT/out/gateway.jsonl"
) &
echo "Lab services started. Add 127.0.0.1 tenant-a.lab.test tenant-b.lab.test to the lab host resolver."
echo "Gateway: https://tenant-a.lab.test:8443 and https://tenant-b.lab.test:8443 (HTTP/3)"
wait
