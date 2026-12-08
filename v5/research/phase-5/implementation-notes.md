# Phase 5 — Proxy Integration and Capability Adapters

## NGINX first integration slice

The initial NGINX lab is implemented under `v5/adapters/nginx/`:

- NGINX OSS version tag `1.28.0-alpine`; immutable digest capture is still required before research campaigns.
- Go controlled origin built from this repository.
- Internal Compose bridge network; only NGINX and the loopback-bound host control port are published.
- Explicit `proxy_cache_lock`, timeout and age settings.
- Cache key includes scheme, upstream host and request URI; it intentionally excludes synthetic tenant/principal headers for the omitted-key experiment.
- No `proxy_ignore_headers` overrides for Cache-Control, Set-Cookie or Vary.
- JSON access log records cache status and origin request identifier without logging Authorization or Cookie values.
- Black-box smoke test verifies route, response bytes and proxy marker.
- Dedicated CI workflow validates Compose, builds and starts the lab, and runs the smoke test.

## Capability and evidence boundary

This first slice proves only the proxy-to-origin path when its smoke test passes. It does not prove that a follower joined NGINX's cache lock, that an internal request was coalesced, or that T0/T1/T2 are all supported. Cache status and a shared origin request identifier remain C/U-level evidence unless correlated native instrumentation is added.

The configured `proxy_cache_lock_timeout` and `proxy_cache_lock_age` are experimental variables: either may permit a waiting request to go upstream. The initial configuration is buffered and makes no progressive-delivery claim.

## Validation status

Implementation committed; GitHub Actions run is required before marking the smoke integration CI-verified. E01–E10 capability validation remains pending. Squid and Trickster are not yet implemented.

## Next acceptance work

1. Verify CI build, NGINX config and smoke test.
2. Resolve immutable image digests and store them in the run manifest.
3. Add cache-state reset and per-run config/image fingerprint capture.
4. Run single-recipient, homogeneous and heterogeneous controls with at least five pilot trials.
5. Add Squid's version-pinned collapsed-forwarding adapter, then Trickster basic/progressive adapter.
