# REMNANT V5 — Proxy Implementation and Issue-History Review, Pass 4

Date: 2026-12-10
Scope: NGINX, Varnish Cache, Apache Traffic Server (ATS), Trickster.
Evidence: Official product documentation, issue tracker, package/source API documentation. This is not yet a line-by-line audit of every pinned source release.

## Executive finding

Generic request coalescing, waitlists, progressive streaming fanout, and HTTP shared-cache eligibility checks are established implementation features. REMNANT's candidate contribution must be narrower: testing application-level recipient eligibility that is not fully represented by ordinary HTTP cacheability signals, verifying each recipient's expected representation, and distinguishing internal attachment evidence from externally observed outcomes.

## 1. NGINX

Primary documentation: https://nginx.org/en/docs/http/ngx_http_proxy_module.html

The official ngx_http_proxy_module documentation states:
- proxy_cache_lock defaults to off.
- When enabled, only one request populates a new cache element for a given proxy_cache_key.
- Other requests wait for a response to appear in cache or for the lock to be released.
- proxy_cache_lock_timeout defaults to 5 seconds. After timeout, the request is passed upstream but its response is not cached.
- proxy_cache_lock_age defaults to 5 seconds. If the original fill has not completed, another request may be passed upstream.
- proxy_cache_bypass controls cache reads; proxy_no_cache controls cache storage. The docs show $http_authorization as a possible condition.

Interpretation: this is miss-population serialization/single-flight behavior, not evidence of progressive follower streaming. Lock timeout and age paths can create additional upstream requests and should be treated separately from follower attachment. A test with locking enabled is a configured treatment, not NGINX default behavior.

Issue-history lead: NGINX issue #1847, opened 2026-10-16: https://github.com/nginx/nginx/issues/1847. The issue reports 500 ms polling intervals for proxy_cache_lock waiters and possible added latency. It is an open issue in the inspected page, not proof of behavior in every release or of a security flaw.

## 2. Varnish Cache

Primary documentation: https://docs.varnish-software.com/book/what-is-varnish/under-the-hood/

The Varnish Book describes a busy object created by the first request and a per-object waiting list for subsequent requests for the same resource. Its disembarking mechanism stores waiting transaction state and returns the worker thread to the pool; waiters can later be woken and redispatched.

VSL reference: https://www.varnish.org/docs/reference/vsl/ . VSL exposes Waitinglist (came off waitinglist), Fetch, Process, Resp, and backend-fetch lifecycle timestamps. These strengthen lifecycle/timing evidence but do not establish recipient-specific authorization or representation correctness.

VCL documentation discusses request coalescing and utils.waitinglist(): https://docs.varnish-software.com/book/vcl/making-changes/ .

Interpretation: waiting-list coalescing is established Varnish behavior. VSL can provide better internal/lifecycle evidence than origin request counts alone, but it is not a recipient correctness oracle.

Research implication: REMNANT's Varnish baseline/tenant-partitioned result remains limited to the tested VCL. Adding tenant context to that cache hash removed observed unauthorized reuse in the confirmatory conditions while preserving same-tenant reuse. Do not generalize to Varnish defaults or all deployments.

## 3. Apache Traffic Server (ATS)

Sources:
- Cache architecture: https://docs.trafficserver.apache.org/en/10.1.x/developer-guide/cache-architecture/architecture.en.html
- HTTP proxy caching / thundering herd: https://docs.trafficserver.apache.org/en/7.1.x/admin-guide/configuration/cache-basics.en.html
- Current records: https://docs.trafficserver.apache.org/en/latest/admin-guide/files/records.yaml.en.html
- Logging fields: https://docs.trafficserver.apache.org/en/10.2.x/admin-guide/logging/formatting.en.html

ATS documents three related mechanisms:

### Read While Writer
Clients may read a partially filled cache object while another transaction writes it. ATS waits until complete response headers have been processed before allowing readers, because it must determine whether the response is cacheable. Configuration and background-fill settings are required.

### Open Read Retry
While an object is being fetched, later requests may wait and retry cache reads a configured number of times before opening their own origin connection. This reduces concurrent origin requests but may serialize requests for uncacheable objects.

### Open Write Fail Action / cache-lock retry
ATS can react to cache write-lock conflicts in several ways. Current documentation describes option 5 as retrying cache read on write-lock failure; combined with RWW, it can collapse concurrent requests without a plugin.

### Native logging signals
ATS 10.2 logging documents chm (cache hit/miss, including HIT_RWW), crra (cache read retry attempts), cwra (cache write retry attempts), and cccs (cache collapsed connection success: -1 attempted but failed, 0 unnecessary, 1 successful subsequent-read collapse).

Interpretation: ATS has richer explicit collapse observability than a generic origin request count. cccs reports cache-collapse success, not whether application authorization was valid or the recipient received the expected tenant representation.

Research implication: capture cccs, chm, crra and related fields in a targeted adapter test if possible. If Phase 6/7 did not collect cccs, this is a missing instrumentation opportunity, not evidence ATS lacks native signals.

## 4. Trickster

Primary documentation: https://trickstercache.org/docs/object-caching/collapsed-forwarding/

Trickster explicitly distinguishes Basic Collapsed Forwarding (waitlist then serve after cache population) and Progressive Collapsed Forwarding (serve simultaneous requests while the object is still downloading, similar to ATS RWW).

Crucially, Trickster says collapsing delivers the same bytes to every joined client and applies RFC 9111 shared-cache rules before fanout. It refuses collapsing for non-GET/HEAD methods, non-200 responses, private/no-store, Set-Cookie, Authorization without appropriate response directives, incompatible Vary, text/event-stream, and objects above configured size limits.

Package API: https://pkg.go.dev/github.com/trickstercache/trickster/v2/pkg/proxy/engines . ProgressiveCollapseForwarder exposes AddClient(io.Writer), Write, IndexRead and completion/wait methods; the API describes data being made available to multiple readers. This confirms the intended PCF abstraction, but exact pinned v2.2.0 source still needs inspection before asserting internals.

Interpretation: Trickster's documented behavior overlaps strongly with REMNANT's progressive delivery mechanics and explicit HTTP eligibility refusal. The distinction is that E10 varies application eligibility while holding HTTP shared-cache eligibility true. That application policy may not be represented by the RFC 9111 signals Trickster lists.

Research implication: treat the instrumented AddClient event as direct registration evidence for that code path only. Determine whether an application-policy predicate is available before AddClient. A proxy may satisfy HTTP cache rules yet still be unsafe for a particular application tenancy model.

## 5. Cross-implementation comparison

| Implementation | In-flight behavior | Progressive/partial delivery | Useful internal evidence | Limitations |
|---|---|---|---|---|
| NGINX | proxy_cache_lock waiters for same cache key | Not established by cited cache-lock docs | Cache status/logging and issue discussion | Lock defaults off; timeout/age can send another upstream request |
| Varnish | Busy object plus per-object waiting list | Requires separate version/config/source verification | VSL Waitinglist and fetch/response lifecycle | Does not establish recipient authorization or expected body |
| ATS | RWW, open-read-retry, write-lock retry/collapse | Yes, partial cache object readable while writer fills it | cccs, HIT_RWW, retry counters | Collapse signal is not application authorization oracle |
| Trickster | Basic waitlist and PCF | Yes, PCF fans out during download | AddClient in PCF abstraction; API docs | HTTP rules may not encode all application-specific policy |

## 6. Consequences for REMNANT's research claim

Claims that are no longer defensible:
- A new request-collapsing or single-flight mechanism.
- A new waiting-list/follower model.
- A new progressive fanout or read-while-write mechanism.
- First cross-tenant cache leakage evaluation.
- First standards-aware refusal of HTTP-ineligible collapse.

Narrow candidate that remains:

> A reproducible differential evaluation of whether concurrent HTTP response reuse preserves recipient-specific application authorization and representation correctness when all requests remain eligible under ordinary HTTP shared-cache rules, with evidence distinguishing internal collapse/attachment from client-visible outcomes.

This remains a candidate, not a proven novelty claim. Trickster's documented refusal rules make the distinction important: the question is not whether standard HTTP eligibility is enforced, but whether application-level recipient constraints not encoded in cache directives, authorization headers, Vary, or cache keys are enforced before shared response fanout.

## 7. Critical follow-up experiment

Design a separate application-policy boundary experiment:
- Keep method, status, Cache-Control, Vary, Authorization and all RFC 9111 cacheability inputs identical across recipients.
- Give each recipient a distinct application tenant/policy identity in metadata not included in the cache key.
- Vary only whether application policy permits sharing.
- Record origin fetch count, proxy-native collapse/registration signals, response status/body digest per recipient, and policy decision timing.
- Include a positive control where tenant identity is incorporated into the cache key or the proxy refuses fanout.
- Do not label this an HTTP protocol-ineligible test.

## 8. Version and evidence caveats

- Official docs are not a substitute for inspecting exact source commits for the pinned versions. Map docs and source to the exact releases before final claims.
- NGINX issue #1847 is one open issue, not a universal performance guarantee.
- Varnish VSL events support lifecycle observation, not recipient correctness.
- ATS cccs is a promising signal and should be captured explicitly if available in the tested release/logging path.
- Trickster docs describe current features and package API; inspect exact v2.2.0 source before asserting internals.
- No reviewed source or issue proves an exploitable vulnerability in product defaults.

## 9. Sources

1. NGINX ngx_http_proxy_module: https://nginx.org/en/docs/http/ngx_http_proxy_module.html
2. NGINX issue #1847: https://github.com/nginx/nginx/issues/1847
3. Varnish Book, Under the hood: https://docs.varnish-software.com/book/what-is-varnish/under-the-hood/
4. Varnish VSL reference: https://www.varnish.org/docs/reference/vsl/
5. Varnish VCL waiting-list example: https://docs.varnish-software.com/book/vcl/making-changes/
6. ATS Cache Architecture: https://docs.trafficserver.apache.org/en/10.1.x/developer-guide/cache-architecture/architecture.en.html
7. ATS HTTP Proxy Caching: https://docs.trafficserver.apache.org/en/7.1.x/admin-guide/configuration/cache-basics.en.html
8. ATS records.yaml: https://docs.trafficserver.apache.org/en/latest/admin-guide/files/records.yaml.en.html
9. ATS Logging Fields: https://docs.trafficserver.apache.org/en/10.2.x/admin-guide/logging/formatting.en.html
10. Trickster Collapsed Forwarding: https://trickstercache.org/docs/object-caching/collapsed-forwarding/
11. Trickster PCF package API: https://pkg.go.dev/github.com/trickstercache/trickster/v2/pkg/proxy/engines
