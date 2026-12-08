# Phase 5 — Proxy Integration and Capability Adapters

## NGINX first integration slice

The initial NGINX lab is implemented under `v5/adapters/nginx/`:

- NGINX OSS version tag `1.30.8-alpine`; immutable digest capture is still required before research campaigns.
- Go controlled origin built from this repository.
- Three-network topology: private internal proxy/origin backend, separate loopback-published origin-control network, and separate loopback-published proxy frontend.
- Explicit `proxy_cache_lock`, timeout and age settings.
- Cache key includes scheme, upstream host and request URI; it intentionally excludes synthetic tenant/principal headers for the omitted-key experiment.
- No `proxy_ignore_headers` overrides for Cache-Control, Set-Cookie or Vary.
- JSON access log records cache status and origin request identifier without logging Authorization or Cookie values.
- Black-box smoke test verifies route, response bytes and proxy marker.
- Dedicated CI workflow validates Compose, builds and starts the lab, and runs the smoke test.

## Squid second integration slice

The Squid lab is implemented under `v5/adapters/squid/`:

- Canonical Ubuntu Squid image tag `ubuntu/squid:7.2-26.04_stable`; the first successful image pull exposed immutable digest `sha256:51e524f1b8c72b5ce15c288ba0b1618771cee09dc1a317b0dd7d81dc4f441312`. The digest must be captured in run manifests and rechecked for each platform.
- Reverse-proxy/accelerator listener with an explicit origin peer and `collapsed_forwarding on`.
- Three-network topology separates the internal origin data-plane backend from loopback-published control and proxy frontend networks.
- Explicit disk cache directory; no overrides that ignore origin cache directives.
- Access log excludes request headers, Authorization and Cookie values.
- Smoke test verifies route and response bytes only; it deliberately does not claim coalescing.
- Squid's documented collapse window is after the first request headers are parsed and before its response headers are parsed. T0 is the primary candidate; T1/T2 are outside that documented window.
- `collapsed_forwarding_access` can restrict eligible requests but cannot force collapse.
- The Canonical image is a Pebble-managed rock. CI therefore validates the effective running service and route instead of assuming a host-style Squid binary path inside the image.

## CI findings and corrections

The first NGINX workflow attempt showed that publishing ports from a Docker network marked `internal: true` did not make the service reachable from the GitHub-hosted runner. The adapter topologies were corrected to separate internal backend traffic from the loopback-published frontend and control networks.

The first Squid workflow attempt showed that the Canonical image is a Pebble-managed rock, not a conventional image with a host-style Squid executable entrypoint. The workflow now validates the running Pebble-managed service through its proxy route instead of invoking an assumed binary path. Fresh CI results are required before validation can be claimed.

## Capability and evidence boundary

A proxy-to-origin smoke test does not prove that a follower joined an internal coalescing operation. Cache status, timing and shared origin request IDs remain indirect evidence unless correlated native instrumentation is validated. The runner's dispatch signal is not proof of proxy receipt or attachment.

For Squid specifically, the documented timing window must be respected when classifying a schedule. An experiment dispatched too late is not a negative correctness result; it is an unsupported-phase or attachment-unverified trial according to the observed evidence.

## Validation status

NGINX and Squid initial lab implementations are committed. Fresh GitHub Actions runs are required after the network and image-entrypoint corrections. E01–E10 capability validation remains pending. Trickster is the next deep integration.

## Remaining acceptance work

1. Verify CI build, proxy configuration and smoke tests for NGINX and Squid.
2. Capture the exact Squid and NGINX image digests in each run manifest.
3. Capture config/image fingerprints and provide deterministic cache-state reset.
4. Run single-recipient, homogeneous and heterogeneous controls with at least five pilot trials.
5. Add Trickster basic and progressive modes, then validate each mode separately.
