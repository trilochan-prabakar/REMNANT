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

The `prism.coalesce_do_chan_returned` counter increments immediately after `singleflight.Group.DoChan` returns. Since DoChan synchronously registers a caller before returning, a delta of four while the controlled origin is held is evidence that all four callers have reached and registered with the same cache filter's singleflight group. The `prism.coalesce_fetch_leader` counter separately records leader closures.

Logs intentionally omit credentials, request headers, cache keys, URL paths, and response bodies. They record only method, URL absolute/scheme/host-presence flags, RequestURI presence, and error state.

## Evidence

The build writes `artifacts/skipper-diagnostic-build.json` with the upstream commit, Go version, transformation-script SHA-256, modified-source SHA-256, and binary SHA-256.

A successful diagnostic build does not establish the cold-miss runtime root cause. That requires running the diagnostic proxy integration and inspecting its correlated logs and counters.
