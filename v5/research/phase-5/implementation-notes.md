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
- GitHub Actions run [48068238220](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068238220) passed Compose validation, image build, startup, host reachability, smoke test and teardown.

## Squid second integration slice

The Squid lab is implemented under `v5/adapters/squid/`:

- Canonical Ubuntu Squid image tag `ubuntu/squid:7.2-26.04_stable`; pulled image digest observed in CI: `sha256:51e524f1b8c72b5ce15c288ba0b1618771cee09dc1a317b0dd7d81dc4f441312`. Capture/verify platform-specific digest in run manifests.
- Reverse-proxy/accelerator listener with an explicit origin peer and `collapsed_forwarding on`.
- Three-network topology separates the internal origin data-plane backend from loopback-published control and proxy frontend networks.
- Explicit disk cache directory; no overrides that ignore origin cache directives.
- Access log excludes request headers, Authorization and Cookie values.
- Smoke test verifies route and response bytes only; it deliberately does not claim coalescing.
- Squid's documented collapse window is after the first request headers are parsed and before its response headers are parsed. T0 is the primary candidate; T1/T2 are outside that documented window.
- `collapsed_forwarding_access` can restrict collapse eligibility but cannot force collapse.
- The Canonical image is a Pebble-managed rock. CI validates the effective running service and route rather than assuming a host-style Squid binary path inside the image.
- GitHub Actions run [48068499186](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068499186) passed Compose validation, image build, service startup, readiness, black-box smoke test and teardown.

## Python analysis CI

The Python analysis workflow [48068398857](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068398857) passed both Ruff and the unit test suite after correcting import ordering.

## Trickster third integration slice

An initial Trickster 2.2.0 lab is implemented under `v5/adapters/trickster/`:

- Two independent instances exercise basic and progressive collapsed forwarding separately.
- Both use the official `reverseproxycache` backend and `proxycache` handler.
- The progressive path explicitly sets `collapsed_forwarding: progressive`; the basic path explicitly selects `basic`.
- The initial cache key includes synthetic tenant, principal, policy and credential context headers plus Accept-Language.
- Each instance has an independent in-memory cache and a separate loopback listener.
- The origin control plane is isolated from the internal origin data plane.
- The smoke test uses a synthetic `no-store` response to validate route/configuration only; it is not a collapsed-forwarding test.
- Official documentation lists conservative refusal conditions including non-GET/HEAD methods, non-200 status, private/no-store, Set-Cookie, unsafe Authorization, Vary mismatch, event streams and oversized responses. These are treated as proxy-specific behavior to validate, not assumptions applied to every proxy.
- T0/T1/T2 phase support is not claimed until measured on this exact build.

## CI findings and corrections

The first NGINX workflow attempt showed that publishing ports from a Docker network marked `internal: true` did not make the service reachable from the GitHub-hosted runner. The adapter topologies were corrected to separate internal backend traffic from the loopback-published frontend and control networks; the corrected NGINX workflow passed.

The first Squid workflow attempts exposed the Canonical image's Pebble-managed entrypoint and binary layout. The workflow now validates the running Pebble-managed service through its proxy route. The corrected Squid workflow passed.

## Capability and evidence boundary

A proxy-to-origin smoke test does not prove that a follower joined an internal coalescing operation. Cache status, timing and shared origin request IDs remain indirect evidence unless correlated native instrumentation is validated. The runner's dispatch signal is not proof of proxy receipt or attachment.

For Squid specifically, the documented timing window must be respected when classifying a schedule. An experiment dispatched too late is not a negative correctness result; it is an unsupported-phase or attachment-unverified trial according to the observed evidence.

## Validation status

NGINX and Squid integration smoke CI passed. Python oracle lint and unit-test CI passed. Trickster's initial implementation is committed but CI and research capability validation are pending. E01–E10 validation remains pending for all proxies.

## Remaining acceptance work

1. Verify Trickster config parsing, both service startups and both route smoke tests.
2. Resolve and record immutable image digests for all proxy and origin images.
3. Capture config/image fingerprints and provide deterministic cache-state reset.
4. Run single-recipient, homogeneous and heterogeneous controls with at least five pilot trials.
5. Complete the E01–E10 matrix for each adapter with phase support and evidence-grade reporting.
