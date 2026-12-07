# REMNANT V4 Phase 6 — Identity Discovery and Adapter Contract

**Status:** Differential identity discovery and version-pinned black-box adapter profiles for Squid 7.8 and Trickster 2.2.0 are implemented. Skipper remains on the shared version-labelled HTTPX black-box profile. No real-proxy adapter currently claims proxy-internal lifecycle phases.

## Identity-dimension discovery

`IdentityDiscoveryEngine` performs controlled one-factor-at-a-time comparisons. For each configured dimension it:
1. Applies the dimension's baseline value to a base request.
2. Sends the baseline request through an injected asynchronous sender.
3. Applies the alternate value without changing other request fields.
4. Sends the variant request.
5. Compares status, selected response-header digest, and body digest.
6. Returns only dimension metadata and cryptographic fingerprints, not raw response bodies or header values.

Supported locations:
- HTTP request header.
- Query parameter.
- Host header.
- HTTP method.

The default selected response headers include Cache-Control, Content-Type, ETag, Location, Set-Cookie, Vary, and the synthetic identity header. Header names are normalized case-insensitively.

### Interpretation boundary

A changed response means that the tested input dimension affected the observed representation in this controlled comparison. It does **not** prove that a proxy uses the dimension in its coalescing key, that it is a security boundary, or that it is safe/unsafe to share. A no-change result is also limited to the tested values, resource, policy, and observation set.

The one-factor-at-a-time engine remains sequential. Pairwise 2×2 interaction probing is provided separately below; neither engine performs automatic candidate generation, cache-key inference, or proxy-specific concurrent coalescing probes.

## Proxy adapter contract

The common contract defines:
- Start/stop lifecycle.
- Reset and controlled configuration.
- Health check.
- Sending a typed request.
- Collecting adapter observations.
- Declared capability phases and response mode.

Supported phase vocabulary includes pre-upstream, upstream request observed, response headers, body streaming, response complete, stale revalidation, and background refresh.

An adapter must declare only phases it can establish with reliable observations. A controlled-origin log proves an upstream request reached the origin; it does not prove the proxy's internal follower queue state. A timing delay is not phase evidence.

The synthetic coalescer remains a test fixture and is not registered as a real proxy adapter.

## HTTPX black-box client

`HTTPXBlackBoxAdapter` implements the common protocol for an already-running HTTP proxy. It supports both an explicit forward-proxy URL and a direct reverse-proxy endpoint mode. It captures the client-visible status/headers/body and elapsed time, and emits only a `RESPONSE_COMPLETE` observation.

It deliberately declares response mode as unknown unless the target adapter has stronger evidence. The adapter does not launch or reconfigure a proxy. Cache reset requires an explicit external callback, and non-empty proxy configuration is rejected rather than silently ignored. The client observation does not prove leader/follower admission, internal queue state, response-header timing, or progressive streaming inside the proxy.

## Version-pinned black-box profiles

### Squid 7.8

`Squid78BlackBoxAdapter` provides a typed adapter contract for the isolated Squid 7.8 integration target. It accepts only an HTTP loopback endpoint and delegates request/response handling to the shared HTTPX black-box client. Its declared version is exactly 7.8.

### Trickster 2.2.0

`Trickster220BlackBoxAdapter` provides the equivalent typed contract for the isolated Trickster 2.2.0 integration target. It accepts only an HTTP loopback endpoint and delegates request/response handling to the shared HTTPX black-box client. Its declared version is exactly 2.2.0.

Both profiles declare only `RESPONSE_COMPLETE`, retain response mode `unknown`, support explicit external reset callbacks, and reject proxy-internal claims. Origin request records remain separate correlation evidence and do not establish internal follower/coalescing admission. Neither profile infers phases from timing, origin request counts, or client completion.

These are black-box adapter profiles, not instrumentation of proxy internals. Further phase support requires a separately validated observation source and tests demonstrating that it establishes the claimed phase.

## Pairwise interaction discovery

`PairwiseInteractionDiscovery` adds a selected-pair 2×2 factorial probe over two identity dimensions. For each pair it tests baseline/baseline, variant/baseline, baseline/variant, and variant/variant requests, then compares response fingerprints to determine whether the observed effect of one dimension changes across the other dimension's levels. The result stores only safe dimension labels, factorial-cell labels, and response fingerprints; raw request values and response bodies are not retained. The `interaction_observed` flag is a descriptive fingerprint-based interaction indicator, not proof of cache-key membership, principal isolation, or a vulnerability. Pair selection is explicit or defaults to all unique pairs; this is not a full higher-order factorial design. `build_pairwise_interaction_report` and `render_pairwise_interaction_report` produce deterministic JSON evidence with all four cell fingerprints, recomputed conditional-effect indicators, `ground_truth: null`, `cache_key_membership: not_tested`, and `security_classification: not_assessed`. Reports validate the four-cell design rather than trusting caller-supplied interaction flags.

## Validation

Tests cover:
- Header, query, host, and method dimension application.
- Independent per-dimension baseline and variant requests.
- Changed and unchanged response fingerprints.
- Case-insensitive response-header fingerprinting.
- No raw body or probe values in discovery results.
- Invalid and duplicate dimension rejection.
- Adapter capability declaration validation.
- HTTPX proxy-client lifecycle, response capture, duplicate Set-Cookie preservation, and explicit unsupported reset/configuration behavior.
- Version identity, loopback-only endpoint validation, request delegation, and response-completion-only observation for Squid and Trickster.
- Pairwise 2×2 factorial coverage, conditional response-effect comparison, pair selection, deterministic labels, and rejection of duplicate/unknown pairs.
- Typed request/response validation.
