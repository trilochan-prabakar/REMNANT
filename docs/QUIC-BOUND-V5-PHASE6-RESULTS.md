# QUIC-BOUND V5 — Phase 6 Concurrency and Adversarial Stress Results

**Research title:** Deterministic, Cross-Implementation Evaluation of HTTP/3 Connection Coalescing and Multi-Tenant Routing Isolation.

**Status:** Phase 6 implementation and full CI validation passed.

- **Branch:** `research/v5-quic-bound`
- **Validated implementation commit:** `e805b717875006a1e5c326042368d3d57eca0a6d`
- **GitHub Actions:** https://github.com/trilochan-prabakar/REMNANT/actions/runs/53314087384
- **Evidence artifact:** `quic-bound-phase0-6-evidence-summary` (ID `18471628346`)

## Objective

Phase 6 evaluates tenant isolation under simultaneous HTTP/3 requests rather than only sequential request demonstrations. It compares correct per-request authority routing with a deliberately faulty connection-scoped routing mode.

Each trial establishes one QUIC/HTTP/3 connection, sends a tenant-A leader request to establish the connection-scoped fault's initial tenant, and then sends a concurrent follower wave across ten tenant authorities. The client, decrypted packet capture, gateway, and backend receipts are independently correlated by unique experiment ID.

## Experimental matrix

Three concurrency limits were evaluated in both routing modes:

| Routing mode | Requested concurrency | Observed peak in-flight | Requests per trial | Wrong-tenant requests |
|---|---:|---:|---:|---:|
| Correct routing | 1 | 1 | 31 | 0 |
| Correct routing | 10 | 10 | 31 | 0 |
| Correct routing | 25 | 25 | 31 | 0 |
| Injected connection-scoped fault | 1 | 1 | 31 | 27 |
| Injected connection-scoped fault | 10 | 10 | 31 | 27 |
| Injected connection-scoped fault | 25 | 25 | 31 | 27 |

Each trial comprises one sequential leader request and 30 follower requests (three requests for each of ten tenant authorities). Across the six trials, 186 HTTP/3 requests were exercised: 93 in the correct-routing condition and 93 in the injected-fault condition.

Every trial independently established:
- 31 client request records with unique experiment IDs.
- 31 decrypted HTTP/3 request observations.
- 31 unique HTTP/3 request stream IDs.
- One observed QUIC network path.
- One gateway connection instance.
- One matching backend receipt per request.
- Matching client, wire authority, stream ID, gateway route, backend identity, and response identity.

## Latency observations

The following are client-observed per-request latencies in the controlled local lab. Percentiles are calculated over the 31 requests in each individual trial.

| Mode | Concurrency | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) |
|---|---:|---:|---:|---:|---:|
| Correct | 1 | 0.747 | 1.193 | 1.290 | 1.290 |
| Correct | 10 | 3.837 | 4.381 | 4.479 | 4.479 |
| Correct | 25 | 6.254 | 7.279 | 7.363 | 7.363 |
| Fault | 1 | 0.663 | 0.835 | 1.382 | 1.382 |
| Fault | 10 | 3.762 | 4.209 | 4.703 | 4.703 |
| Fault | 25 | 6.172 | 6.985 | 7.017 | 7.017 |

These measurements describe this local synthetic environment only. They are not production performance estimates or a statistical comparison across independent repeated runs.

## Findings

### Correct-routing condition

All 93 requests across concurrency levels 1, 10, and 25 reached their expected tenant backend. No wrong-tenant responses were observed. The 10- and 25-request in-flight limits were actually reached, not merely configured.

### Injected connection-scoped fault

The fault condition first establishes tenant A as the connection's leader tenant. The intentionally faulty gateway then reuses that tenant selection for all follower authorities.

For each concurrency level:
- Tenant A's three follower requests remained on tenant A.
- The three requests for each of tenants B through J were routed to tenant A.
- The client response identity and independent tenant-A backend receipts confirmed 27 wrong-tenant deliveries.

Across all three fault trials, 81 wrong-tenant requests were observed. This is expected controlled fault-injection behavior, not a vulnerability discovered in an external proxy.

## Validation

The final full GitHub Actions run completed successfully:
- Python oracle and stress tests: **33 passed**.
- Go gateway: build, vet, and tests passed.
- Go backend: build, vet, and tests passed.
- Chromium HTTP/3 baseline and Phase 1 controls passed.
- Ten-tenant campaign passed.
- Traefik HTTP/3 campaign passed.
- Phase 6 concurrency and adversarial stress campaign passed.
- Sanitized evidence artifact uploaded successfully.

The artifact was inspected after upload. It contains the Phase 6 client, wire, gateway, backend, packet-capture, and summary evidence. **No TLS keylog files are included.**

## Limitations

Phase 6 is a controlled local stress evaluation, not a production-scale benchmark. It uses one aioquic client process, one HTTP/3 connection per trial, ten local tenant backends, and one gateway connection. The concurrency values are bounded at 25. It does not yet cover distributed clients, real network impairment, high-volume soak testing, randomized scheduling across independent runs, or statistically powered comparisons.

## Reproduction

On the documented Ubuntu 24.04 lab environment, run:

```bash
bash v5-quic-bound/scripts/run-phase6-stress.sh
```

The script runs all six safe/fault trials, captures and decrypts HTTP/3 traffic, correlates client/wire/gateway/backend evidence, and fails if the observed concurrency or tenant-isolation outcomes differ from the expected controls.
