#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/certs" "$ROOT/out"
chmod 700 "$ROOT/certs" "$ROOT/out"
openssl req -x509 -newkey rsa:3072 -sha256 -nodes -days 7 \
  -keyout "$ROOT/certs/lab-key.pem" -out "$ROOT/certs/lab.pem" \
  -subj "/CN=tenant-a.lab.test" \
  -addext "subjectAltName=DNS:tenant-a.lab.test,DNS:tenant-b.lab.test" \
  -addext "basicConstraints=critical,CA:TRUE"
chmod 600 "$ROOT/certs/lab-key.pem"
chmod 644 "$ROOT/certs/lab.pem"
printf 'Generated short-lived lab certificate for tenant-a.lab.test and tenant-b.lab.test\n'
printf 'Add the certificate to the isolated test browser trust store only; never use it outside the lab.\n'
