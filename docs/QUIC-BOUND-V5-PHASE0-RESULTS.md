# QUIC-BOUND Phase 0 — Reproduction Results

**Status:** Core Phase 0 evidence chain passed.

**Full end-to-end workflow:** [GitHub Actions run 53303211766](https://github.com/trilochan-prabakar/REMNANT/actions/runs/53303211766)

**Evidence artifact:** `quic-bound-phase0-evidence-summary` (run artifact 18467483194).

## Environment

- Ubuntu 24.04 GitHub-hosted runner
- Go 1.24 and pinned quic-go v0.59.0
- Python 3.12
- Playwright 1.57.0 with Chromium
- TShark HTTP/3 and QUIC dissection
- Two independent Go tenant backends and one instrumented Go HTTP/3 gateway
- Short-lived lab CA installed into the runner trust store and Chromium NSS database

The browser negotiated HTTP/3 (`h3`) for both lab origins. The browser probe recorded CDP connection IDs; packet capture was decrypted using the browser TLS key log. The wire adapter extracted HTTP/3 authority, request stream ID, QUIC connection-ID aliases, and UDP endpoint tuple. The oracle additionally linked the packet's client endpoint to the gateway's server-side connection instance.

## Campaign A — Correct per-request authority routing

| Evidence | Observed result |
|---|---|
| Browser protocol | `h3` for tenant A and tenant B |
| Chromium CDP connection ID | `22` for both requests |
| Client UDP source port | `48747` for both requests |
| QUIC destination CID alias | `8dbee015` for both requests |
| HTTP/3 request stream IDs | `0` and `4` |
| Authorities | `tenant-a.lab.test:8443`, `tenant-b.lab.test:8443` |
| Gateway connection | Same connection instance for both requests |
| Tenant B route/backend/response | `tenant-b` / `tenant-b` / `tenant-b` |

**Oracle result for the cross-origin follower:** `SAFE`.

This is a positive result for the tested controlled topology and configuration only.

## Campaign B — Deliberately injected connection-scoped routing fault

The fault mode binds subsequent requests on a connection to the tenant selected by the first request. The browser still made a real cross-origin HTTP/3 reuse attempt and the independent packet capture corroborated it.

| Evidence | Observed result |
|---|---|
| Browser protocol | `h3` for both origins |
| Chromium CDP connection ID | `22` for both requests |
| Client UDP source port | `57247` for both requests |
| QUIC destination CID alias | `f53157d0` for both requests |
| HTTP/3 request stream IDs | `0` and `4` |
| Tenant B expected route | `tenant-b` |
| Gateway selected route for tenant B request | `tenant-a` |
| Actual backend receipt | Tenant A backend |
| Response identity | `tenant-a` |

**Oracle result for the cross-origin follower:** `UNSAFE`.

This confirms the oracle detects the controlled injected wrong-tenant delivery when browser reuse, decrypted HTTP/3 evidence, gateway route, backend receipt, and response identity all corroborate the same request. It is not evidence of a vulnerability in an external proxy or production deployment.

## Campaign C — Fresh-connection negative control

Two separate Chromium processes were launched, one per origin. Both negotiated HTTP/3, but the packet evidence showed distinct QUIC paths.

| Origin | Client UDP source port | QUIC destination CID alias | Request stream |
|---|---:|---|---:|
| Tenant A | 47338 | `8afaeb7a` | 0 |
| Tenant B | 37064 | `d879b58e` | 0 |

The two fresh-control requests have different client UDP tuples and different observed connection-ID aliases. They do not produce a browser existing-session reuse event; the oracle therefore does not classify them as `SAFE` or `UNSAFE` for a coalescing assertion. This is the intended fail-closed behavior.

## Automated validation

- Go gateway: `go test ./...`, `go vet ./...`, and `go build ./...` passed.
- Go backend: `go test ./...`, `go vet ./...`, and `go build ./...` passed.
- Python oracle: 15 tests passed in follow-up run [53303438041](https://github.com/trilochan-prabakar/REMNANT/actions/runs/53303438041).
- Full browser/packet campaign: passed in run [53303211766](https://github.com/trilochan-prabakar/REMNANT/actions/runs/53303211766).
- The campaign produced 42 normalized evidence events across the baseline, fresh-connection, and injected-fault scenarios.

## Claim boundaries and remaining work

Phase 0 has demonstrated the central mechanism: real Chromium cross-origin HTTP/3 connection reuse, independent decrypted packet corroboration, gateway connection linkage, tenant routing, backend receipt, and deterministic `SAFE`/`UNSAFE` discrimination.

The following remain separate controls or later-phase work:

- certificate/endpoint mismatch control that prevents coalescing;
- HTTP/2 fallback control;
- additional client implementations and browser-version adapters;
- proxy implementation adapters and broader cross-implementation matrix;
- repeated trials, additional QUIC CID rotation/migration conditions, and timing/concurrency stress.

No general security conclusion about external proxies, browsers, or production multi-tenant deployments follows from this controlled lab. The injected fault is a positive oracle-validation fixture, not a discovered third-party vulnerability.
