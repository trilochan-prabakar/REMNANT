#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/certs" "$ROOT/out/multi-tenant"
SAN=""
for i in {0..9}; do
  letter=$(printf "\\$(printf '%03o' $((97+i)))")
  [[ -n "$SAN" ]] && SAN+=","
  SAN+="DNS:tenant-$letter.lab.test"
done
openssl req -x509 -newkey rsa:3072 -sha256 -nodes -days 7 \
  -keyout "$ROOT/certs/multi-key.pem" -out "$ROOT/certs/multi.pem" \
  -subj "/CN=tenant-a.lab.test" \
  -addext "subjectAltName=$SAN" \
  -addext "basicConstraints=critical,CA:TRUE"
chmod 600 "$ROOT/certs/multi-key.pem"
chmod 644 "$ROOT/certs/multi.pem"
