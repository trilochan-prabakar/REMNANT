# REMNANT V4 — Prior-Art Register

**Review date:** 2026-12-03  
**Purpose:** Record close prior art, separate related problem classes, and prevent unsupported novelty claims.

This is a living register, not a claim that the entire literature or all source repositories have been exhaustively searched. A candidate novelty claim remains provisional until targeted searches and source-level verification are complete.

## 1. Directly overlapping request-coalescing disclosures

### Squid CVE-2016-10003 / SQUID-2016:10

- NVD: https://nvd.nist.gov/vuln/detail/cve-2016-10003
- Vendor advisory: https://www.squid-cache.org/Advisories/SQUID-2016_10.txt
- Red Hat tracking record: https://bugzilla.redhat.com/show_bug.cgi?id=CVE-2016-10003
- Affected versions: Squid 3.5.0.1–3.5.22 and 4.0.1–4.0.16.
- Fixed versions: Squid 3.5.23 and 4.0.17.
- Root cause: incorrect HTTP request-header comparison caused collapsed forwarding to classify some private responses as suitable for delivery to multiple clients.
- Patch references: https://www.squid-cache.org/Versions/v3/3.5/changesets/SQUID-2016_10_a.patch and https://www.squid-cache.org/Versions/v4/changesets/squid-4-14956.patch.

This is longstanding direct prior art for private-response disclosure through collapsed forwarding. It predates the current project by a decade and must be treated as a historical regression case, not a new problem statement.


### Zalando Skipper GHSA-9hwf-c47m-j4pg

- Advisory: https://github.com/zalando/skipper/security/advisories/GHSA-9hwf-c47m-j4pg
- Published: 2026-10-15
- Describes cross-user response disclosure through cold-miss request collapsing in the `cache()` filter.
- Different Authorization credentials can map to one route+URL singleflight key unless configured identity headers are included.
- The coalesced serve path can return the leader's response to followers even when the response is `Cache-Control: private, no-store`.
- The advisory includes a deterministic Go proof of concept: a miss-counting barrier holds the leader while a second principal joins; the test verifies one upstream fetch and cross-user body disclosure.
- This is direct prior art for leader/follower coalescing, deterministic barriers, cross-user cold-miss leakage, and private/no-store bypass at the fan-out path.

**Version verification:** The release record for v0.28.37 explicitly labels it a security fix for GHSA-9hwf-c47m-j4pg and points to target commit `dbf1338b8f9c5e8459418606aff3d8c4ea96f519`. This confirms v0.28.37 as the patched test target. The advisory header lists affected versions through v0.28.36, while its detailed description also contains a stale/inconsistent statement through v0.27.33. For controlled regression, use v0.28.36 as the pre-fix candidate and v0.28.37 as the patched candidate, and verify both image digests before recording results.

### Skipper source-level fix and follow-up regression

- Fix commit: https://github.com/zalando/skipper/commit/dbf1338b8f9c5e8459418606aff3d8c4ea96f519 (2026-10-15, PR #4344).
- Patched release: https://github.com/zalando/skipper/releases/tag/v0.28.37; the release explicitly identifies the GHSA as the security fix and points to the fixing commit.
- The fix introduces a shared `storeDecision` gate and follower-specific independent fetch when the leader response is not storeable and no matching identity is proven by `keyHeaders` or `Vary`.
- The change adds a regression test named `TestCoalesceCrossUserConfusion` that expects two independent upstream fetches and verifies each user receives its own response.
- Follow-up commit: https://github.com/zalando/skipper/commit/dde329e0da039d1bd427a997344edfc9977eb2b4 (2026-11-04, PR #4403), which fixes body ownership, incomplete reads, cancellation, and miss accounting for independently fetched followers.
- A further method-safety fix is present in https://github.com/zalando/skipper/commit/e900bffbcd305ef6834318b06329b92c177cd06a (2026-12-01, PR #4458).

These commits establish that the exact cold-miss disclosure case has been fixed and regression-tested in Skipper. They are mandatory regression targets for PRISM-Cache, not novelty claims.

## 2. HTTP caching requirements

### RFC 9111 — HTTP Caching

- https://www.rfc-editor.org/rfc/rfc9111.html
- Section 3.5 constrains shared-cache reuse of responses to requests carrying Authorization.
- Section 4 describes response reuse requirements, including URI/method matching and Vary matching.
- Section 4 explicitly recognizes request collapsing as a way to combine incoming requests on a cache miss, while requiring that a response be reusable for each request it satisfies.
- This is the normative basis for response-sharing eligibility checks. PRISM-Cache must model policy exceptions accurately rather than treating all authenticated responses as categorically unshareable.

## 3. Existing proxy coalescing architectures

### Squid collapsed forwarding

- https://www.squid-cache.org/Doc/config/collapsed_forwarding/
- The directive is documented for Squid v7 through v4 and older releases; it is unavailable in v8.
- With the feature enabled, concurrent requests for the same URI may be held behind the first request before response headers are known.
- The documentation defines the relevant race window as after the first request headers are parsed and before the corresponding response headers are parsed.
- Squid also documents `collapsed_forwarding_access`, an eligibility ACL evaluated before response headers arrive: https://www.squid-cache.org/Doc/config/collapsed_forwarding_access/

### Trickster collapsed forwarding

- https://trickstercache.org/docs/object-caching/collapsed-forwarding/
- Documents Basic waitlist-based collapsed forwarding and Progressive Collapsed Forwarding, which streams bytes to simultaneous clients while the upstream response is still downloading.
- Documents refusal conditions including private/no-store, Set-Cookie, Authorization without applicable shared-cache permission, Vary mismatches, event streams, and response size limits.
- This makes Trickster a useful contrasting architecture, but it must be tested to verify current release behavior rather than assuming documentation guarantees every runtime path.

## 4. Other proxy request-collapsing behavior

### Fastly request collapsing and private responses

- https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/
- Explicitly documents the waiting-list model, leader request, and the fact that a `private` response must be used only for the request that triggered the fetch.
- Queued requests are dequeued and processed independently after a private response. Fastly also documents hit-for-pass, pass-on-request, stale/revalidation, and streaming cache behavior.
- This is direct prior art for safe handling of non-cacheable/private coalesced responses and for lifecycle distinctions. PRISM-Cache must test actual release behavior rather than present these as new concepts.

### Apache Traffic Server collapsed forwarding

- https://cwiki.apache.org/confluence/spaces/TS/pages/34024142/Collapsed+Forwarding
- Describes read-while-writer/collapsed forwarding and the requirement to detach additional collapsed connections and start their own origin sessions when the response proves non-cacheable.
- Related architecture and eligibility behavior; target-specific runtime semantics need verification.

### Nginx proxy cache lock

- https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_cache_lock
- Documents single-request cache population locking, lock age, lock timeout, and the behavior of requests that cannot wait for the cache lock.
- This is a related coalescing primitive but not identical to every implementation's response fan-out behavior.

## 5. Authentication-state and helper behavior

### Squid proxy authentication

- https://wiki.squid-cache.org/Features/Authentication
- Documents successful Basic authentication result caching (one hour by default) and the configurable `credentialsttl`.
- Describes NTLM and Negotiate results as connection-state-associated, with different caching semantics.
- This is prior art for credential/result caching and expiry windows. It does not by itself establish the interaction with a coalesced response's per-recipient authorization.

### Squid helper queues

- https://wiki.squid-cache.org/KnowledgeBase/TooManyQueued
- Documents concurrency and queue limits for authentication helpers, including stateful NTLM/Negotiate behavior.
- Relevant to helper delay and queueing, but not evidence of a coalescing disclosure.

### Chromium HTTP authentication throttling

- https://chromium.googlesource.com/playground/chromium-org-site/+/refs/heads/main/developers/design-documents/network-stack/http-authentication-throttling.md
- Describes a pending authentication-cache state and queues requests while an authentication result is unresolved, then resumes them based on success/failure.
- This is not HTTP cache request collapsing, but it is prior art for explicit PENDING authentication state and coordinating concurrent requests around authentication completion.

### HashiCorp Vault Proxy cache revocation behavior

- https://developer.hashicorp.com/vault/docs/agent-and-proxy/proxy/caching
- Documents cache eviction for dynamic secrets when renewals fail or revocation operations are observed, while acknowledging that out-of-band revocation may remain unknown to the proxy.
- Prior art for secret-cache invalidation and revocation visibility, but not the same as per-recipient coalesced response authorization.

## 6. Related cache-isolation vulnerabilities (not identical mechanisms)

### Undici shared-cache Set-Cookie disclosure

- https://github.com/nodejs/undici/security/advisories/GHSA-2jfj-6hjv-fm6j
- Describes a shared-cache interceptor storing and re-serving Set-Cookie across callers.
- This is shared-cache response leakage, not necessarily an in-flight request-coalescing defect.

### Hono Cache Middleware Vary leakage

- https://github.com/advisories/GHSA-p77w-8qqv-26rm
- Describes cross-user cache leakage when Vary: Authorization or Vary: Cookie is not handled as an exclusion/partitioning signal.
- Related identity-dimension prior art; not the same as a cold-miss singleflight fan-out race.

### Centrifugo CVE-2026-49998 — application-level singleflight trust-domain collision

- Advisory: https://github.com/advisories/GHSA-g6vg-wj8f-48cj
- NVD: https://nvd.nist.gov/vuln/detail/cve-2026-49998
- Fix PR: https://github.com/centrifugal/centrifugo/pull/1142
- Fix commit: https://github.com/centrifugal/centrifugo/commit/15d785015c6f318c1b68ea40b813699c9f8bd2c4
- Fixed in Centrifugo v6.8.1.
- The JWKS cache and singleflight lookup were keyed only by `kid`, allowing one issuer's cached key to verify another issuer's token when both used the same `kid`.
- This is not HTTP response coalescing, but it is directly relevant adjacent prior art for principal/trust-domain namespacing of singleflight keys and cross-tenant authentication state.

### Existing web-cache testing frameworks

- HCache: https://github.com/phantomnothingness/HCache — automated web cache poisoning detection research tool associated with ACM CCS 2024.
- CacheShadow: https://github.com/1amrahul/CacheShadow — automated cache-poisoning and cache-deception probes, including Vary and key-variation testing.
- cache-detective: https://github.com/cerberauth/cache-detective — CLI analysis of HTTP cacheability, live cache state, CDN behavior, Vary handling, and cache security surfaces.
- These tools establish prior art for broad cache-key discovery, cacheability diagnostics, and automated web-cache security testing. They do not, based on the reviewed documentation, establish a phase-aware multi-proxy in-flight coalescing/authentication-state experiment matrix. This distinction requires source-level verification before it can support a novelty claim.

### OWASP Web Security Testing Guide

- https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/02-Configuration_and_Deployment_Management/14-Web_Cache_Poisoning/
- Provides established procedures for authenticated/personalized content, two-user cache tests, and tenant-isolation checks.
- Differential identity probing and cache-key discovery are not novel by themselves.

### OWASP Web Cache Security Cheat Sheet

- https://cheatsheetseries.owasp.org/cheatsheets/Web_Cache_Security_Cheat_Sheet.html
- Covers cross-tenant leakage, cache-key completeness, response classification, and authorization checks before serving cached application data.

## 7. Adjacent but distinct coalescing problem

### HTTP/3 connection coalescing / connection contamination

- https://datatracker.ietf.org/doc/draft-rajappa-httpbis-connection-contamination/
- Discusses reuse of a QUIC connection across origins and possible cross-tenant routing contamination.
- This is connection coalescing, not HTTP request collapsing/singleflight. It is outside the current V4 implementation scope but should be considered as adjacent future work, not conflated with request coalescing.

## 8. Current novelty assessment

### Not novel on its own
- Concurrent leader/follower request coordination.
- A deterministic barrier that guarantees a follower joins an in-flight leader.
- Cross-user disclosure on a cold cache miss.
- Serving a private/no-store leader response to a follower.
- Basic cache-key/identity-dimension discovery.
- General cross-user and cross-tenant cache testing.
- Basic versus progressive collapsed forwarding.

### Candidate contribution requiring further verification
A systematic evaluation methodology that combines:
1. A structured matrix of supported coalescing lifecycle points (including response-header and streaming/body phases where observable).
2. Independent credential-validity and authentication-result state transitions placed at those points.
3. Per-recipient authorization and response-sharing oracles.
4. Cross-architecture comparison of buffered and progressive fan-out behavior.
5. Correlated evidence from each client, the authentication helper, origin, and proxy adapter.
6. Ablation against a single cold-miss race test and static-authentication baselines.

This candidate is not declared novel yet. Further searches must include academic databases, proxy source histories, regression suites, and prior security advisories for each target adapter. If an equivalent framework or methodology is found, the research claim must be narrowed or replaced.

## 9. Next targeted prior-art tasks

- Resolve the Skipper advisory's affected/fixed version discrepancy from the fix commit and tagged source.
- Search academic work for stateful authentication, revocation, and concurrent request coalescing interactions.
- Inspect Squid, Trickster, Varnish, Apache Traffic Server, and Skipper source paths for per-recipient authorization and response fan-out behavior.
- Search test suites for follower-specific checks, response eligibility re-evaluation, and progressive-stream cancellation/revocation.
- Identify whether any published framework already automates a cross-proxy phase/state matrix. Record negative searches as search logs, not proof of absence.
