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

NGINX, Squid and Trickster integration smoke CI passed (runs [48068238220](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068238220), [48068499186](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068499186), and [48073554118](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48073554118)). Python oracle lint and unit-test CI passed. Trickster's version tag is pinned at 2.2.0; its immutable platform-specific image digest was not emitted by the workflow and remains outstanding. These smoke workflows establish startup and route behaviour only. E01–E10 capability validation remains pending for all proxies.

## Remaining acceptance work

1. Resolve and record the immutable platform-specific image digests for Trickster, NGINX, and the origin; retain the known Squid digest with its platform context.
2. Capture config/image fingerprints and provide deterministic cache-state reset.
3. Run single-recipient, homogeneous eligible and heterogeneous eligible/ineligible controls with at least five pilot trials per primary experiment cell.
4. Test basic and progressive Trickster modes independently and empirically establish T0/T1/T2 support.
5. Complete the E01–E10 matrix for each adapter with phase support and evidence-grade reporting.

## Provenance capture utility

The Python analysis package now includes the `remnant-provenance` CLI. It hashes the exact scenario and adapter configuration files, records the source Git revision and runtime fingerprint, and inspects each proxy/origin image through the local Docker daemon. It distinguishes local image IDs from registry repository digests and explicitly marks missing immutable digests rather than inventing them. Unit tests cover byte-exact hashing, digest absence, and manifest metadata.

- Implementation commit: `7d552a4df1bc13cd33dd7e5a6b49b59beffc5dc2`
- Python analysis CI including Ruff and pytest passed: [run 48075099115](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48075099115).
- Campaign commands for NGINX, Squid, Trickster basic and Trickster progressive are documented in `v5/adapters/README.md`.
- The utility is currently an explicit pre-run capture step, not automatically invoked by the Rust runner. The resulting `provenance.json` must be kept beside the runner outputs for the same campaign.
- The Squid digest previously observed in CI is not automatically substituted for the locally inspected image metadata; each campaign captures the actual local image state and platform.

This closes the tooling/documentation gap for provenance capture, but actual per-campaign digest capture and E01–E10 experiments remain outstanding.

## Provenance-first campaign launcher

The shared `v5/adapters/run-campaign.sh` launcher now performs provenance capture and then invokes the Rust runner into the same artifact directory. It requires the adapter's Compose stack to be built and running, accepts explicit proxy image/config/scenario/URL inputs, and records the locally built origin image ID separately from registry digests. It does not reset cache state or start services; those remain explicit preconditions so the launcher cannot silently alter an experimental treatment.

- The adapter guide contains tested command shapes for NGINX, Squid, Trickster basic and Trickster progressive.
- Bash syntax and help-path validation are included in Python Analysis CI: [run 48076278041](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48076278041) passed Ruff, pytest, `bash -n`, and launcher help execution.
- The launcher is invoked through `bash` because the GitHub Contents API-created script is not guaranteed to carry an executable file mode.

The launcher is not a substitute for a real campaign run. No proxy digest or coalescing outcome is claimed until it is captured on the campaign host and the pilot matrix is executed.


## Confirmatory tenant-canary campaign — 2026-12-08

The first 100-repetition T0 confirmatory campaign completed successfully on source revision `140be44f7df34f5c052692346af6307e3b1837bf`. The full evidence artifact is available from [workflow run 48088825788](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48088825788), artifact [16181620304](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48088825788/artifacts/16181620304), SHA-256 `6ed8d39c1415ee9a2b76d2fbfa42006919918ed1f302b60da5aeef22463b1349`.

The confirmatory treatment used different deterministic body canaries for tenant A and tenant B. Across 100/100 repetitions, both the tested NGINX 1.30.8 and Squid 7.2 adapter configurations returned the tenant-A canary to the cross-tenant tenant-B recipient. In all 100 repetitions for each, the recipient's origin-request identifier matched the leader's. The report classifies these as unauthorized reuse; the independent representation dimension is failed for all 100 cross-tenant rows.

The explicit `Vary: X-Remnant-Context-Tenant` control partitioned the cross-tenant recipient correctly in 100/100 repetitions for NGINX and Squid. Trickster 2.2.0 Basic and Progressive also partitioned correctly in 100/100 repetitions in the omitted-Vary treatment because both tested configurations explicitly include tenant, principal, policy and credential headers in their cache keys. Both Trickster modes also passed the Vary control.

All eight confirmatory reports contain 300 valid recipient rows (100 repetitions × 3 recipients). The leader's row is expected to be inconclusive as the source response; follower outcomes are the relevant reuse/partition observations. Full tables, canary hashes, image digests, and limitations are recorded in [confirmatory-findings-2026-12-08.md](confirmatory-findings-2026-12-08.md).

**Claim boundary:** this is a reproducible recipient-boundary representation failure for the exact tested NGINX/Squid adapter configurations, not a universal product vulnerability claim. Shared origin-request identifiers provide response-path correlation but do not prove an internal coalescing waiter attached to a particular flight. Runner and origin attachment evidence remains grade U. The campaign is T0 only; T1/T2 remain untested.


## Squid StoreID independent cache-key control — 2026-12-09

The separate Squid 7.2 StoreID adapter completed in [campaign workflow #48283588443](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48283588443). Its evidence artifact [16272953316](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48283588443/artifacts/16272953316), SHA-256 `2edead0872713aeb6d35ba08818effac913c6f4f3def48f882e32101c41fbac0`, was downloaded and inspected.

With tenant omitted from response `Vary` but included in Squid's StoreID storage key, the cross-tenant recipient received the expected tenant-B canary in 100/100 repetitions; all 300 recipient rows were valid and the report recorded 100 correct partitions, zero unauthorized reuse. The Vary+StoreID control also had 300/300 valid rows and 300/300 passing representation checks; 22 cross-tenant trials used fallback rather than reuse, which is a valid outcome and not a representation mismatch.

The V5 campaign, general test, V3 test and V4 test workflows on commit `82ecf0498a790c4f3ca2c2acc24ccb74392fcb4f` all passed. The expanded findings and artifact digest are recorded in `confirmatory-findings-2026-12-08.md`.

Interpretation: the StoreID result independently supports cache-key partitioning as the effective mitigation for the tested Squid configuration. It does not establish a universal Squid defect or prove internal flight attachment. T1/T2 remain outstanding.
