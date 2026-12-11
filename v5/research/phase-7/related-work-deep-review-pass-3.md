# REMNANT V5 — Related-Work Deep Review, Pass 3

**Date:** 2026-12-10  
**Purpose:** Inspect primary source text for the strongest overlaps and refine the novelty boundary.  
**Scope warning:** This is a focused technical review, not a systematic review or proof of priority.

## 1. Most consequential prior art: Fastly request collapsing and streaming miss

Primary source: Fastly, “Request collapsing.”  
https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/

The documentation is unusually specific and materially overlaps with the mechanics of REMNANT's experiment:

- A request arriving while a fetch is already in progress can attach to a waiting list.
- If the response is cacheable, the result can satisfy the waiting requests.
- If the response is private, queued requests are dequeued and processed individually.
- Pass-on-response / hit-for-pass can stop the response from satisfying queued requests and cause individual origin fetches.
- The behavior depends on whether the response is cacheable and on the cache configuration.
- The documentation describes the possibility of sequential processing when an uncacheable response cannot be used for the queue and no hit-for-pass marker can be created.
- With streaming miss enabled, a cache object is created once response headers are available. A later request may receive bytes already buffered and then the remainder of the ongoing response, if the partial object is still fresh.
- If the in-progress object becomes stale before the stream ends, a later request can initiate another origin fetch.

Fastly, “Using Streaming miss for push messaging.”  
https://www.fastly.com/documentation/guides/concepts/real-time-messaging/streaming-miss/

This explicitly describes combining streaming miss and request collapsing to distribute an ongoing response to multiple clients, including long-lived server-sent-event use cases.

**Direct consequence:** REMNANT must not claim novelty for:
- waiting-list attachment / collapsed requests;
- a later request joining after response headers;
- receiving buffered bytes plus the continuing stream;
- the generic interaction of private responses with queued requests;
- the general idea that cacheability and freshness determine whether followers share a response.

The documentation does not itself establish a peer-reviewed security evaluation of heterogeneous application-authorization cohorts, recipient-specific expected-body oracles, or the evidence model used by REMNANT. That is a distinction in source type and scope, not proof that no such paper exists.

## 2. RFC 9111 — normative boundary

Primary source: RFC 9111, HTTP Caching, Section 4.  
https://www.rfc-editor.org/rfc/rfc9111.html

RFC 9111 says a cache may use a stored/storable response to satisfy multiple requests when reuse is allowed for those requests, and explains that this enables collapsing requests into one forward request on a miss. If the returned response cannot be used for some or all collapsed requests, those requests must be forwarded to be satisfied.

**Direct consequence:** distinguish:
- HTTP protocol cache reuse eligibility;
- application-specific permission to share a representation;
- whether the actual bytes delivered are the expected representation.

REMNANT's current E10 experiment intentionally varies application eligibility while holding HTTP shared-cache eligibility true. It is not a full factorial test of protocol eligibility.

## 3. Primary-paper inspection: Cached and Confused (USENIX Security 2020)

Paper: Mirheidari et al., “Cached and Confused: Web Cache Deception in the Wild.”  
https://www.usenix.org/conference/usenixsecurity20/presentation/mirheidari  
Full text inspected: https://arxiv.org/pdf/1912.10190

The paper's abstract and introduction describe a large-scale empirical study of web cache deception. Its threat mechanism is path confusion: the origin and cache interpret a URL differently, allowing private information or tokens to be stored and later retrieved. The paper's methodology is automated discovery over real sites, with CDN behavior analysis and responsible disclosure.

**Overlap with REMNANT:**
- empirical security evaluation of web-cache behavior;
- leakage of private information and authorization tokens;
- configuration-dependent CDN/cache behavior;
- repeatable testing methodology.

**Material difference:**
- WCD is a URL/path interpretation and storage problem;
- REMNANT's E10 is a concurrent in-flight response reuse experiment;
- the paper does not, in the inspected sections, establish a mixed-eligibility concurrent follower cohort, phase-controlled arrival barriers, or a per-recipient expected-body oracle.

**Novelty implication:** “first empirical methodology for cache security” is not a defensible framing. The narrow concurrent-recipient methodology remains a candidate only.

## 4. Primary-paper inspection: Optimal Probabilistic Cache Stampede Prevention (PVLDB 2015)

Paper: Vattani, Chierichetti and Lowenstein, “Optimal Probabilistic Cache Stampede Prevention.”  
https://doi.org/10.14778/2757807.2757813  
Full text inspected: https://cseweb.ucsd.edu/~avattani/papers/cache_stampede.pdf

The paper formalizes cache stampedes when concurrent requests observe expiration and regenerate the same item. It compares strategies including external regeneration, locking, waiting for regeneration and probabilistic early expiration, then develops XFetch.

**Overlap:**
- concurrent cache misses;
- coordinating or waiting on in-flight regeneration;
- experimental and analytical study of concurrency behavior.

**Difference:**
- its central problem is stampede prevention and regeneration scheduling;
- it does not study HTTP request authorization, multi-tenant response sharing, recipient-specific representation correctness, or HTTP proxy streaming response fanout.

**Novelty implication:** Do not claim novelty for concurrent miss coordination or waiting as a generic technique. The paper is adjacent rather than a direct substitute for REMNANT's security question.

## 5. Evidence table: inspected versus not yet inspected

| Source | Full text inspected in this pass? | What can safely be concluded |
|---|---:|---|
| Fastly request collapsing docs | Yes, primary documentation text | Explicit waiting-list, private-response, streaming-miss behavior overlaps with mechanics |
| Fastly streaming-miss guide | Yes, primary documentation text | Streaming miss plus collapsing is an established use case |
| RFC 9111 | Search excerpt and prior audit inspection; section identified | Normative cache reuse/collapsing boundary |
| Cached and Confused | Yes, arXiv PDF | WCD empirical security methodology is prior art, but distinct threat mechanism |
| Optimal Probabilistic Cache Stampede Prevention | Yes, PDF | Cache-miss coordination and waiting are prior art, distinct objective |
| CLOSER 2024 WCD methodology | No, source endpoint inaccessible in this pass | Retain as a lead only; do not make detailed claims until text is inspected |
| ACM ICN PIT/collapsed-forwarding paper | No, DOI endpoint inaccessible in this pass | Retain as a lead only; do not make detailed claims until text is inspected |
| HTTP/3 connection-contamination draft | Not re-inspected in this pass | Adjacent connection-level coalescing; distinct layer |

## 6. Refined novelty position

**Current conclusion: candidate methodology, novelty unverified.**

Proposed precise framing:

> We present a reproducible, recipient-level differential evaluation of concurrent HTTP shared-cache response reuse under mixed application-eligibility cohorts. The evaluation combines controlled request-arrival phases, per-recipient expected-representation verification, cross-proxy adapter measurements, and explicit evidence grades separating client-observable response outcomes from directly observed native follower registration.

This is deliberately a methods/evaluation claim, not a new cache algorithm.

Even this narrower formulation is not yet established as novel. The next review must find and inspect work specifically on:
- authorization-aware request coalescing / single-flight;
- HTTP reverse-proxy streaming cache concurrency;
- multi-tenant cache response fanout;
- test oracles for per-client response correctness;
- instrumentation of native waiter/follower attachment.

## 7. Research design implications

1. Preserve E10 as application-eligibility experiment; do not relabel it protocol-ineligible.
2. If a three-axis claim is desired, design a separate protocol-ineligible arm with explicit RFC-based semantics and safe controlled origin responses.
3. Consider a follow-on matrix that distinguishes:
   - same tenant / same expected representation;
   - different tenant / same representation;
   - different tenant / different representation;
   - application-ineligible but HTTP-cacheable;
   - protocol-ineligible;
   - authorization decision known before lookup versus only after origin response.
4. Use native attachment evidence only where a proxy exposes a trustworthy event or instrumentable code path. Do not infer attachment from low latency or a single origin request alone.
5. Preserve the current narrow Varnish finding: the tested tenant-partitioned VCL configuration eliminated observed unauthorized reuse in its confirmatory cells while retaining same-tenant reuse. Do not generalize to defaults or all Varnish deployments.

## 8. Search limitations and reproducibility note

Searches in this pass used targeted web-indexed queries for request coalescing, collapsed forwarding, HTTP cache, streaming miss, waiting lists and single-flight. Direct Google Scholar result export was not available in this environment. Therefore, do not describe this as a completed Google Scholar systematic search, nor report a comprehensive result count. The prior pass's Google-Scholar-targeted query wording should be understood as search targeting, not a verified Scholar database export.

A publishable related-work review still requires database-specific query logs, date/time, inclusion/exclusion criteria, deduplication, abstract/full-text screening, and independent review.

## 9. References

1. Fastly. Request collapsing. https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/
2. Fastly. Using Streaming miss for push messaging. https://www.fastly.com/documentation/guides/concepts/real-time-messaging/streaming-miss/
3. Fielding, Nottingham and Reschke. RFC 9111: HTTP Caching. https://www.rfc-editor.org/rfc/rfc9111.html
4. Mirheidari et al. Cached and Confused: Web Cache Deception in the Wild. USENIX Security 2020. https://arxiv.org/abs/1912.10190
5. Vattani, Chierichetti and Lowenstein. Optimal Probabilistic Cache Stampede Prevention. PVLDB 8(8), 2015. https://doi.org/10.14778/2757807.2757813
6. Berto et al. A Methodology for Web Cache Deception Vulnerability Discovery. CLOSER 2024. https://www.scitepress.org/publishedPapers/2024/126920/pdf/index.html (lead; full text not inspected in this pass)
7. Dehghan et al. On the Analysis of Caches with Pending Interest Tables. ACM ICN 2015. https://doi.org/10.1145/2810156.2810161 (lead; full text not inspected in this pass)
8. Rajappa. Mitigating HTTP/3 Connection Contamination in Multi-Tenant and CDN-Fronted Deployments. IETF Internet-Draft. https://datatracker.ietf.org/doc/draft-rajappa-httpbis-connection-contamination/
