# REMNANT V4 Phase 10 — Interaction Discovery and Experimental Orchestration

**Status:** Implemented and CI-validated on 7 December 2026 at commit `66ed50c7d5e482497b17e66cca832ba6cc4f931c`. Real-proxy response-policy controls are exposed by the integration origin, but adapter observations remain black-box and are limited to client-visible response completion. Proxy-specific behavior must be validated per pinned release; unsupported internal phases are not inferred. See [workflow run 47785520724](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47785520724).

## Scope

Phase 10 combines:
- Pairwise identity-dimension interaction discovery.
- Authentication-state transitions isolated per factorial cell.
- Phase-aware scheduling.
- Public, private, and no-store response directives.
- `Vary` request-header dimensions.
- Principal-specific `Set-Cookie` response headers.
- Conditional ETag revalidation and stale/revalidation cache directives.
- Explicit capability and interpretation boundaries for real proxy adapters.

## Pairwise identity experiments

`PairwiseInteractionExperimentRunner` executes selected pairs of identity dimensions as a 2×2 factorial design:
1. Baseline / baseline.
2. Baseline / variant.
3. Variant / baseline.
4. Variant / variant.

Each cell receives a fresh event journal and authentication controller. In phased mode, a two-participant admission barrier gates each cell; configured transitions occur after both participants arrive and before release. In concurrent mode, transitions are applied immediately before that cell's sender dispatch. The four cells are still sequential isolated runs; concurrent mode does not mean four cells are launched simultaneously.

Revoked and expired credentials produce synthetic 403 decisions; delayed authentication produces a synthetic 503 pending decision. The injected sender is not called for denied or pending cells. Cell reports preserve transition timing, auth state/decision, response status, fingerprints, event count, and barrier-release status.

The report is descriptive evidence only. It explicitly leaves ground truth null, cache-key membership untested, and security classification unassessed. A response fingerprint interaction is not proof of cache-key membership, response sharing, principal isolation, or a vulnerability.

## Controlled-origin response policies

`OriginLab.configure_response_policy` configures a resource with:
- Exactly one cache visibility directive: `public`, `private`, or `no-store`.
- Optional `Vary` request-header names.
- Optional ETag generation and `If-None-Match` handling.

The origin emits the configured `Cache-Control` and `Vary` response headers. Configured Vary dimensions are reflected into a synthetic `vary_values` payload member so experiments can verify that the representation changed with the named request header. ETags are calculated from stable representation fields, excluding per-request identifiers. A matching conditional request receives a bodyless 304; an outdated validator after a controlled content update receives the new 200 representation and ETag. The origin accepts stale-while-revalidate and stale-if-error directives as policy inputs, but does not itself simulate a proxy's stale-object store or background refresh. Principal-specific `Set-Cookie` values can be configured using `set_principal_response_header`.

The origin is a controlled synthetic fixture. Its cache directives and ETag behavior provide deterministic inputs; they do not model every proxy's storage, freshness, collapsed-forwarding, or background-refresh implementation.

## Synthetic coalescer controls

`SyntheticCoalescer` can be configured with explicit `vary_headers`. Their request values are incorporated into the synthetic flight key and forwarded to the origin. Conditional `If-None-Match` and `If-Modified-Since` request headers are forwarded and included in flight-key separation so conditional and unconditional requests are not collapsed into one synthetic flight.

The fixture preserves `Cache-Control`, `Vary`, `ETag`, and `Set-Cookie` response headers. It is an in-flight singleflight/coalescing model, not a persistent HTTP cache. Consequently, a response carrying `private` or `no-store` is not evidence that a real proxy stores or does not store the response. Persistent cache storage and freshness behavior must be evaluated against the real target.

## Recipient oracle

The recipient oracle supports principal-specific response-header checks through `response_headers` and `known_principal_headers`. A response containing a known foreign principal's header value is classified UNSAFE, including a foreign `Set-Cookie` value. Raw cookie values and canaries must not be written to durable event metadata or public reports.

Missing or unrecognized evidence remains INCONCLUSIVE. A status code, cache header, origin request count, or identical response body alone is not a security verdict.

## Real-proxy integration boundary

The loopback integration origin exposes explicit controls for:
- Public cacheable responses versus private/no-store responses.
- Request-header variation with a `Vary` response header.
- Principal-specific `Set-Cookie` values.
- ETag and conditional 304 revalidation.

The existing pinned adapters for Squid 7.8 and Trickster 2.2.0, and the HTTPX profile used for Skipper, currently declare only `RESPONSE_COMPLETE` with response mode `unknown`. They do not expose proxy-internal leader/follower admission, response-header timing, stale serving, or background refresh. Origin observations correlate upstream fetches but cannot prove those internal phases.

The official real-proxy matrix's established private/no-store cross-principal experiment remains the validated baseline. The additional policy controls are deterministic integration-origin fixtures and must not be reported as measured proxy behavior until a target-specific experiment exercises them and records sufficient evidence. Unsupported target behavior is reported as unsupported/unobserved, not as a failed phase or a pass.

## Validation coverage

Tests cover:
- Four-cell pairwise identity factorial coverage and interaction indicators.
- Fresh auth state and journal per cell, phased barrier release, revoked/expired denial, and delayed-auth pending behavior.
- Public, private, and no-store response directives.
- Vary header emission and representation variation.
- Principal-specific Set-Cookie emission and foreign-header oracle detection.
- Stable ETag generation and conditional 304 revalidation.
- Vary-aware synthetic flight partitioning and forwarding.
- Conditional request forwarding and flight isolation.
- Preservation of cache-control, Vary, ETag, and Set-Cookie through the synthetic coalescer.
- Cross-feature wiring of pairwise identity probes, auth/scheduling orchestration, and origin response-policy controls.

## Completion criteria

Phase 10 is complete when the focused Phase 10 tests, full V1/V2/V3/V4 regression suite, and applicable proxy integration workflows pass; documentation and evidence distinguish synthetic controls from real-proxy observations; and PR #15 remains open as a draft until an explicit release decision.
