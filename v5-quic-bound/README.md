# QUIC-BOUND V5

**Research title:** Deterministic, Cross-Implementation Evaluation of HTTP/3 Connection Coalescing and Multi-Tenant Routing Isolation.

QUIC-BOUND is an additive, isolated V5 research project in REMNANT. It evaluates whether real cross-origin HTTP/3 connection reuse preserves tenant isolation across a request-routing path. It does not assume that connection reuse is itself a vulnerability.

## Status

- Project identity and research question: established.
- Repository isolation: branch `research/v5-quic-bound`, based on the immutable `v4.0.0` release commit.
- Phase 0 implementation: Go HTTP/3 gateway, separate tenant backends, fail-closed Python oracle, local lab scripts, and GitHub Actions validation committed.
- Go toolchain: 1.24, matching the pinned quic-go v0.59.0 module requirement.
- **Phases 0–7 core evidence chain is under validation:** Chromium and aioquic HTTP/3 requests, decrypted packet evidence, cross-implementation proxies, ten-tenant routing, QUIC path migration, and concurrent safe/fault campaigns are implemented and validated. Phase 7 adds isolated network impairment trials with a fail-closed evidence validator. See the [Phase 6 results](../docs/QUIC-BOUND-V5-PHASE6-RESULTS.md) and [Phase 0 results](../docs/QUIC-BOUND-V5-PHASE0-RESULTS.md).

## Components

| Component | Language | Purpose |
|---|---|---|
| HTTP/3 gateway | Go / quic-go | HTTP/3 ingress, connection-instance correlation, per-request routing and explicit fault mode |
| Tenant backends | Go | Independent tenant receipt evidence and response identity |
| Browser probe | Python / Chromium CDP | Real HTTP/3 protocol and connection-ID observation across two origins |\n| Wire adapter | Python / TShark | Decrypted HTTP/3 authority, stream ID, QUIC CID and endpoint evidence |\n| Evidence collector | Python | Append-only source stream collation |\n| Evidence oracle | Python | Fail-closed deterministic request-level classification |
| Lab scripts | Bash | Short-lived SAN certificate and local lab startup |
| CI | GitHub Actions | Go build/vet/test and Python oracle tests |

## Quick start

Requirements: Go 1.24+, OpenSSL, curl, and a Linux environment.

1. Add `127.0.0.1 tenant-a.lab.test tenant-b.lab.test` to the isolated lab host resolver.
2. Run `bash v5-quic-bound/scripts/run-lab.sh`.
3. The gateway listens on UDP port 8443; the two backend services listen on TCP ports 9001 and 9002.
4. The default routing mode is `per-request-authority`. To exercise the intentionally unsafe connection-scoped fault in the isolated lab, set `QB_ROUTING_MODE=connection-scoped-fault`.

The certificate is short-lived and lab-only. Never commit private keys, browser keylogs, raw NetLogs, or packet captures. For the complete Chromium + packet-capture campaign, run `bash v5-quic-bound/scripts/run-browser-campaign.sh` on Ubuntu 24.04 with Go 1.24, OpenSSL, tcpdump, TShark, NSS certutil, and Playwright Chromium available. The campaign runs the normal authority-routing baseline, a separate-process fresh-connection control, and a deliberately faulty connection-scoped routing mode; it requires `SAFE` for the baseline and `UNSAFE` for the injected fault.

## Oracle contract

A security classification is not produced from gateway logs alone.

- `SAFE` requires one uniquely correlated browser request, explicit browser existing-session reuse evidence, independent decrypted HTTP/3 wire evidence linking the same connection and a stream ID, one gateway route, one backend receipt, and one matching response identity.
- `UNSAFE` requires independent backend receipt under the wrong tenant.
- Missing or contradictory evidence is `INCONCLUSIVE`.

See:
- [Phase 0 prototype specification](research/phase-0-prototype.md)
- [Normalized evidence event schema](schemas/evidence-event.schema.json)
- [Oracle implementation](analysis-python/quic_bound/oracle.py)
- [Gateway](gateway-go/main.go)
- [Tenant backends](backend-go/main.go)

## Isolation

All QUIC-BOUND work belongs under `v5-quic-bound/` on `research/v5-quic-bound`. V1–V4, current `main`, and open PRs #19/#20 are out of scope and must remain untouched.


## Phases 1–6 execution

The core experimental work for Phases 1–6 has been implemented and validated. The execution reports record the controls, client/proxy adapters, ten-tenant routing, QUIC path migration, and the six concurrency/fault stress trials:

[Phases 1–5 execution results](../docs/QUIC-BOUND-V5-PHASES-1-5-RESULTS.md)

[Phase 6 concurrency and adversarial stress results](../docs/QUIC-BOUND-V5-PHASE6-RESULTS.md)

Successful end-to-end workflow: [GitHub Actions run 53314087384](https://github.com/trilochan-prabakar/REMNANT/actions/runs/53314087384).

Additional reproduction commands:
- Ten-tenant baseline and injected-fault campaign: bash v5-quic-bound/scripts/run-multi-tenant-campaign.sh
- Traefik HTTP/3 proxy campaign: bash v5-quic-bound/scripts/run-traefik-campaign.sh
- Phase 6 concurrent safe/fault stress matrix: bash v5-quic-bound/scripts/run-phase6-stress.sh


## Phase 7 — network impairment and resilience

Phase 7 adds eight isolated safe/fault trials across delay+jitter, packet loss, packet reordering, and bandwidth-rate profiles. Client and server run in dedicated network namespaces joined by veth interfaces; tc netem is scoped to those interfaces only. The campaign correlates HTTP/3 client, decrypted wire, gateway, and backend evidence under each impairment profile. See [Phase 7 methodology](../docs/QUIC-BOUND-V5-PHASE7-RESULTS.md). Results are pending CI validation.
