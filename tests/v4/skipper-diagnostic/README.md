# PRISM-Cache diagnostic Skipper build

This build is an isolated diagnostic copy of Skipper v0.28.37. It is not an official release image and must never replace the pinned v0.28.36/v0.28.37 release-image tests.

## Reproducibility

Run:

```bash
bash scripts/v4/build_skipper_diagnostic.sh
```

The script checks out the exact upstream commit `dbf1338b8f9c5e8459418606aff3d8c4ea96f519`, applies `scripts/v4/instrument_skipper_diagnostic.py`, runs `gofmt`, executes the upstream cross-user regression test, and builds the diagnostic binary.

The transformation is deliberately fail-closed: each expected source anchor must occur exactly once. A changed upstream source layout stops the build instead of applying a partial or approximate edit.

## Instrumentation boundary

The transformation only adds diagnostic log records and counters to the cold-miss coalescing path. It does not change the request clone, URL, RequestURI, headers, cache key, routing path, or fetch function. In particular, it does not use the background-revalidation loopback path.

The `prism.coalesce_do_chan_returned` counter increments immediately after `singleflight.Group.DoChan` returns. This proves that each caller entered the singleflight API, but **does not by itself prove that all callers joined the same active flight**: a leader can fail or finish before later callers arrive, allowing each later caller to become a new leader. The `prism.coalesce_fetch_leader` counter records leader closures. Same-flight proof requires the leader's fetch to remain blocked while all four admissions are observed, followed by exactly one leader.

Logs intentionally omit credentials, request headers, cache keys, URL paths, and response bodies. They record only method, URL absolute/scheme/host-presence flags, RequestURI presence, and error state.

## Evidence

The build writes `artifacts/skipper-diagnostic-build.json` with the upstream commit, Go version, transformation-script SHA-256, modified-source SHA-256, and binary SHA-256.

A successful diagnostic build does not establish the cold-miss runtime root cause. That requires running the diagnostic proxy integration and inspecting its correlated logs and counters.


## Separate loopback-replay experiment

`scripts/v4/build_skipper_loopback_experiment.sh` builds a second diagnostic-only binary from the same pinned upstream commit. It first applies the observational instrumentation, then applies the isolated experiment in `scripts/v4/experiment_skipper_loopback.py`.

The experiment replays `revalidationRequest(ctx)` through Skipper's own listener, sets `X-Cache-Revalidate`, clears `RequestURI`, and supplies the listener URL. This follows the upstream RFC-mode background-revalidation pattern, but remains an experiment, not a production fix or official release result.

The matrix runs the pure diagnostic binary and loopback experiment separately. The controlled origin records whether `X-Cache-Revalidate` reaches it; the experiment must keep this internal header out of origin traffic. Its results are reported under `experimental_acceptance` and do not substitute for pinned official release-image checks.


## Separate direct-backend cold-miss experiment

`scripts/v4/build_skipper_direct_backend_experiment.sh` builds a third diagnostic-only binary from the same pinned upstream commit. It applies the observational instrumentation and then uses the static route's `ctx.BackendUrl()` and `ctx.OutgoingHost()` to construct an absolute cold-miss fetch request, clearing `RequestURI`. This mirrors the request-construction steps already present in Skipper's direct background-revalidation dispatch, but applies them experimentally to the cold-miss path.

This variant is deliberately limited to the controlled static-backend integration route. It preserves the request path, query, and headers, and does not add the internal `X-Cache-Revalidate` header. It is not a general production correction and does not establish that direct dispatch is correct for dynamic backends or every filter-chain configuration.

For this experiment, the controlled origin remains blocked until all four `DoChan` admissions are observed. The acceptance evidence requires four admissions, exactly one leader, and the appropriate origin/request-ID results. Same-principal public-cacheable requests must produce one origin request and one shared origin ID; different-principal private/no-store requests must remain isolated. Results are reported separately as `direct_backend_experiment_acceptance` and never replace official release-image checks.
