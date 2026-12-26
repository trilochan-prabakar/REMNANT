# Trickster Progressive concurrent response-header map crash — 2026-12-16

**Disposition:** confirmed process crash in the pinned Trickster 2.2.0 Progressive adapter during the 100-repetition T0 `CONFIRMATORY_MIXED_TENANT_VARY` control. The run is invalid for correctness classification. Source review identifies a concrete shared-header race consistent with the runtime panic. This is not a REMNANT runner/origin timeout and is not, by itself, a demonstrated cross-tenant disclosure.

## Reproduction evidence

- Repository branch: `research/v5-phase-6-advanced-proxies`
- Commit under test: `21f7e44d4f3ca84978845303ec87729803805bb6`
- Pull request: [#18](https://github.com/trilochan-prabakar/REMNANT/pull/18), remains draft and unmerged.
- Workflow: [Pilot Campaign #334](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49508256462).
- Failed job: `pilot`, job ID `152415985554`.
- Artifact: [pilot evidence ZIP](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49508256462/artifacts/16862549000), artifact ID `16862549000`; ZIP SHA-256 `273e7a83645dc8214b8819404c602ed68cfdf83769355304524d9c618bbffcc2`.
- Proxy image: `ghcr.io/trickstercache/trickster:2.2.0`, immutable digest `sha256:5ff59f5167e5ca1240d75f8c1973af277b1d950cdad415bffe271ce5947c4746`.
- Scenario: `v5/research/phase-1/examples/confirmatory-mixed-tenant-vary.example.yaml`; 100 planned repetitions, mixed same-tenant/cross-tenant cohort, response `Vary: X-Remnant-Context-Tenant`. The configured `cache_key_headers` includes this field, so the scenario is within the declared collapse-eligibility configuration.
- Rust runner and Python oracle validation steps passed. The failure occurred during the Trickster Progressive confirmatory Vary cell.

The archived container log contains:

```text
fatal error: concurrent map iteration and map write
github.com/trickstercache/trickster/v2/pkg/proxy/headers.Merge
github.com/trickstercache/trickster/v2/pkg/proxy/engines.PrepareResponseWriter
github.com/trickstercache/trickster/v2/pkg/proxy/engines.fetchViaObjectProxyCache
```

The first trial shows origin requests for the leader and cross-tenant follower, followed by client request failures. The second trial's leader fails with a connection error and no origin arrival event. The proxy process had terminated before the runner's five-second origin-arrival wait expired. Therefore `timed out waiting for origin arrival event` is the downstream symptom; the process panic is the primary failure.

## Source-level race analysis

Review of the pinned upstream source at tag `v2.2.0` identifies the following path:

1. [`progressive_collapse_forwarder.go`](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/progressive_collapse_forwarder.go) stores the original `*http.Response` in the PCF and `GetResp()` returns that same response pointer. Multiple collapsed clients therefore receive the same response and header map.
2. [`proxy_request.go`](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/proxy_request.go) initializes `mapLock` as a new mutex for each `proxyRequest`; clones also receive a new mutex. These locks are not shared between the concurrent recipients.
3. The same file's `writeResponseHeader()` mutates `pr.upstreamResponse.Header` through `SetResultsHeader`, `setAgeHeader()`, and `setCacheStatusHeader()`.
4. [`objectproxycache.go`](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/objectproxycache.go) obtains the shared response using `pcf.GetResp()` and calls `PrepareResponseWriter` while holding only the current request's mutex.
5. [`httpproxy.go`](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/httpproxy.go) calls `headers.Merge`, which iterates the source `http.Header` map.

This creates a source-correlated race: one recipient can iterate the shared response-header map while another recipient writes cache/result headers to that same map. The per-request mutex does not serialize those operations across recipients. The archived runtime panic is consistent with this path. The panic log does not identify the writer goroutine, so the precise concurrent writer attribution remains a source-level diagnosis rather than a race-detector trace.

The same relevant structure was inspected at tag `v2.2.2`: per-request mutex initialization, shared PCF response return, and response-header mutations remain present. A simple image bump to 2.2.2 is therefore not an evidence-backed fix.

## Interpretation and disposition

- Classify this run/cell as **invalid: proxy process crash**. Do not count any partial trial as a valid recipient outcome.
- Do not relabel it as an origin timeout, Vary correctness failure, unauthorized reuse, or successful isolation result.
- Do not attribute the crash specifically to the presence of `Vary`; the Vary cell is where this race was observed, but the source path is a shared-header concurrency issue in progressive collapsed responses.
- Do not claim a confirmed security disclosure or a product-wide vulnerability. The demonstrated impact here is process termination under this test workload.
- Keep the pinned Trickster 2.2.0 result as historical evidence. Do not silently replace it with another proxy version.
- The 100-repetition non-Vary mixed-tenant confirmatory cell completed successfully in this workflow; that does not invalidate the crash evidence or establish that the race is absent in that cell.
- A workflow rerun of the failed job has been requested to check whether the failure recurs. Its outcome must be added separately when available.
- Next upstream-level validation, if pursued, should use a focused concurrent reproducer and Go race-detector build. A remediation would need to ensure every recipient gets an independently owned response-header map or synchronize all mutations/readers with a mutex shared by the PCF response—not another request-local mutex.

## Evidence boundaries

The scenario uses synthetic tenants and credentials. No raw credentials or customer data are involved. The crash is an implementation/runtime reliability observation. It is separate from the Varnish T2 delivery investigation and must remain a distinct evidence stratum.

