# REMNANT V5 — Squid Adapter

## Pinned target

- Squid image: `ubuntu/squid:7.2-26.04_stable`.
- Tested amd64 campaign digest: `ubuntu/squid@sha256:d8e75e1a8f5adec31a0a48876e7e00e73d5bc2da1d11b78b7ad12b4546498733`. Campaign provenance records the platform-specific digest; re-resolve when changing architecture or tag.
- Origin: REMNANT V5 Go controlled origin, built from the repository's existing origin Dockerfile.
- Mechanism: Squid `collapsed_forwarding on`.
- Mode: reverse-proxy/accelerator listener with an explicit origin peer.

Squid 8 is intentionally not selected: the documented `collapsed_forwarding` directive is unavailable in v8.

## Start

From this directory:

```bash
docker compose -f compose.yaml config --quiet
docker compose -f compose.yaml up --build -d
docker compose -f compose.yaml ps
```

The proxy is published only on `127.0.0.1:3128`; the origin control listener is published only on `127.0.0.1:8099`. The origin data plane is reachable only on the internal backend network. Proxy frontend and origin control are separate networks, so the origin data plane is not published.

## Smoke test

```bash
python smoke_test.py
```

The smoke test checks the reverse-proxy route, response bytes and proxy marker using a synthetic `no-store` response. It does not test collapsed forwarding.

## Runner

```bash
cargo run --manifest-path ../../runner-rust/Cargo.toml -- run \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --proxy-url http://127.0.0.1:3128 \
  --origin-control-url http://127.0.0.1:8099 \
  --output-dir ./artifacts/squid-e10
```

The E10 example is a negative/control scenario. Do not interpret a successful run as evidence of safe coalescing.

## Phase support and interpretation

Squid documents collapse eligibility for concurrent requests received after the first request headers are parsed and before the corresponding response headers are parsed. Therefore:

- T0 is the primary candidate schedule, provided the runner's dispatch and origin observations actually place followers inside that window.
- T1 and T2 are outside the documented collapse window and must be recorded as unsupported for this mechanism unless empirical evidence establishes a different behavior for this exact build/configuration.
- `collapsed_forwarding` is disabled by default and is explicitly enabled here.
- `collapsed_forwarding_access` can restrict eligible requests but cannot force a request to collapse.
- A shared origin request ID, reduced origin count, or waiting client is not by itself proof of internal follower attachment.

The cache key and cacheability rules remain Squid's own behavior. The initial smoke test does not validate Authorization, Vary, tenant partitioning, response directives, or the full E01–E10 matrix.

## Logging and safety

The access log records timestamp, client address, method, URI, status, byte count, Squid result and elapsed time. It does not log request headers, Authorization or Cookie values. The permissive `http_access allow all` is acceptable only because the proxy port is loopback-bound and the backend/control networks are separated. Never expose this configuration to an untrusted network.

## Reset and stop

```bash
docker compose -f compose.yaml down -v
```

This removes the cache volume and resets the lab to a cold state.

## Validation status

Phase 5 adapter integration is complete. The 100-repetition T0 campaign reproduced the wrong-tenant canary in 100/100 cross-tenant repetitions for the default URL-key configuration; explicit Vary and the separate StoreID tenant-key control partitioned representations correctly. T1/T2 are outside Squid 7.2's documented collapsed-forwarding window and are classified unsupported for this mechanism, not correctness failures. Native waiter attachment is not instrumented; attachment evidence remains C/U. Extended E01–E10 coverage remains follow-on research.
