# QUIC-BOUND V5 — Phases 1–5 Execution Results

**Research title:** Deterministic, Cross-Implementation Evaluation of HTTP/3 Connection Coalescing and Multi-Tenant Routing Isolation.

**Status:** Core experimental implementation and validation for Phases 1–5 completed.

**Validation workflow:** https://github.com/trilochan-prabakar/REMNANT/actions/runs/53310060027  
**Evidence artifact:** quic-bound-phase0-5-evidence-summary (artifact ID 18471195204)  
**Branch:** research/v5-quic-bound  
**Validated commit:** 15add59013b14af1f9dc4f2a586157c47282e90e

## Executive summary

The completed campaign extends the Phase 0 prototype with protocol controls, an independent HTTP/3 client, two additional proxy implementations, ten-tenant routing experiments, and client-initiated QUIC path migration.

The successful workflow completed all four jobs:
- Gateway Go build, vet and tests.
- Backend Go build, vet and tests.
- Python oracle and adapter tests: 26 passed.
- Chromium, Caddy, Traefik, aioquic, ten-tenant and path-migration campaign.

The evidence artifact contains packet captures, normalized browser/wire/gateway/backend events, qlog lifecycle records, and proxy access logs. TLS key logs were excluded from the artifact.

## Phase 1 — Negative controls and protocol validation

**Result: Passed for the executed controls.**

### Endpoint-mismatch control
- Tenant A resolved to 127.0.0.1 and Tenant B to 127.0.0.2.
- Both requests negotiated HTTP/3.
- Chromium reported distinct connection IDs: 22 and 30.
- Both responses came from the expected tenant backends.
- The control was classified PASS because the two origins used distinct HTTP/3 connections.

### HTTP/2 fallback control
- Tenant A negotiated HTTP/3.
- Tenant B negotiated HTTP/2.
- Both responses came from their expected tenant backends.
- The control was classified PASS.

The existing separate-process fresh-connection control also remains in the campaign. The endpoint-mismatch control is the coalescing-prevention case used here; a separate certificate-SAN-mismatch test was not added.

## Phase 2 — Multi-client instrumentation

**Result: Passed for Chromium and aioquic.**

The campaign retains Chromium's real browser-session evidence and adds an independent aioquic HTTP/3 client adapter.

The aioquic adapter:
- Negotiated HTTP/3.
- Sent requests for tenant-a.lab.test and tenant-b.lab.test over one QUIC connection.
- Received tenant A and tenant B response identities respectively.
- Produced TLS key-log and decrypted packet evidence.
- Was independently correlated by request ID with two HTTP/3 wire requests on one QUIC path.

This is a same-connection multi-authority client experiment. It does not claim that aioquic implements browser-style automatic origin-pool coalescing.

## Phase 3 — Cross-implementation proxy evaluation

**Result: Passed across three independently implemented HTTP/3 routing systems.**

Evaluated implementations:
1. QUIC-BOUND Go reference gateway using quic-go.
2. Caddy HTTP/3 reverse proxy.
3. Traefik HTTP/3 reverse proxy.

Caddy and Traefik both:
- Negotiated HTTP/3 for the two tenant origins.
- Returned the correct tenant identities.
- Produced independent decrypted HTTP/3 wire evidence.
- Were observed by Chromium using the same HTTP/3 connection ID across the two origins in the tested configuration.

The reference gateway also retains the baseline correct-routing and injected wrong-tenant campaigns.

These results apply to the pinned versions and controlled configurations in this lab, not to every deployment of those products.

## Phase 4 — Multi-tenant topology and routing evaluation

**Result: Ten-tenant baseline and injected-fault campaigns passed.**

The gateway now accepts a configurable authority-to-tenant/upstream route map. An example configuration defines ten tenant authorities and ten independent backend services.

### Correct-routing baseline
- Ten authorities, tenant A through tenant J.
- Ten requests sent over one aioquic HTTP/3 connection.
- Ten decrypted HTTP/3 wire requests.
- Ten matching gateway route decisions.
- Ten independent backend receipts.
- Every response identity matched its expected tenant.

### Injected connection-scoped routing fault
The same ten-tenant topology was repeated with the deliberately faulty connection-scoped routing mode.

- The first request selected tenant A.
- The next nine authorities, tenants B through J, were deliberately routed to tenant A.
- The backend independently recorded the wrong-tenant receipts.
- The client observed tenant A response identity for those nine follower requests.

This is a controlled fault-injection result, not a discovered vulnerability in an external proxy.

A deterministic 72-configuration Phase 4 matrix generator is also present. The executed campaign covers the ten-tenant dedicated-backend topology and its injected connection-scoped fault; it does not claim that every generated topology/routing/request-class combination has been run.

## Phase 5 — QUIC connection lifecycle evaluation

**Result: Client-initiated path migration and qlog lifecycle evidence passed.**

The Go migration client used one HTTP/3 connection across two local UDP paths.

| Observation | Before migration | After migration |
|---|---|---|
| Client local endpoint | 127.0.0.1:41261 | 127.0.0.2:35627 |
| HTTP/3 request | Tenant A | Tenant B |
| Stream ID | 0 | 4 |
| QUIC CID alias observed on wire | 26dc2c8b | 26dc2c8b |

The client successfully validated the new path with QUIC path probing and switched to it. Decrypted packet evidence showed the changed client source endpoint while retaining the same observed CID alias. The gateway independently recorded both requests on the same server connection instance, qb-conn-000009, with the remote address changing between requests. Both requests reached their correct tenant backends.

The qlog adapter extracted:
- 28 NEW_CONNECTION_ID frames.
- 5 RETIRE_CONNECTION_ID frames.
- 4 PATH_CHALLENGE frames.
- 4 PATH_RESPONSE frames.

The campaign asserted that CID issuance and retirement were present and that at least one path-challenge token matched a path-response token.

This is a controlled local path-migration experiment. It is not a test through a real NAT device, and does not claim to exhaust NAT rebinding, all migration timing conditions, or every CID-rotation strategy.

## Validation summary

| Area | Result |
|---|---|
| Phase 0 baseline and injected fault | Passed previously |
| Phase 1 endpoint mismatch | Passed |
| Phase 1 HTTP/2 fallback | Passed |
| Phase 2 Chromium + aioquic | Passed |
| Phase 3 Go reference + Caddy + Traefik | Passed |
| Phase 4 ten-tenant baseline | Passed |
| Phase 4 ten-tenant injected fault | Passed |
| Phase 5 path migration | Passed |
| Phase 5 qlog CID/path evidence | Passed |
| Python tests | 26 passed |
| Go gateway tests/build/vet | Passed |
| Go backend build/vet | Passed |
| Full GitHub Actions workflow | Passed |

## Remaining boundaries

The core Phases 1–5 implementation is complete, but the following broader research dimensions remain for later expansion:
- Firefox-specific browser instrumentation and additional client versions.
- Additional proxy implementations beyond the Go reference gateway, Caddy and Traefik.
- Full execution of every generated Phase 4 matrix combination, including alternate shared-backend topologies and routing configurations.
- Real NAT-device rebinding and broader network-path conditions.
- Repeated trials, timing/concurrency stress, statistical comparison and full experimental analysis.

These are not silently counted as completed. They belong in the later comprehensive evaluation work.

## Reproduction

From a clean Ubuntu 24.04 environment with the documented dependencies installed:

- Core browser, negative-control, aioquic, migration and Caddy campaign: bash v5-quic-bound/scripts/run-browser-campaign.sh
- Ten-tenant baseline and injected-fault campaign: bash v5-quic-bound/scripts/run-multi-tenant-campaign.sh
- Traefik HTTP/3 campaign: bash v5-quic-bound/scripts/run-traefik-campaign.sh

The GitHub Actions workflow runs the campaigns and retains the sanitized evidence artifact.
