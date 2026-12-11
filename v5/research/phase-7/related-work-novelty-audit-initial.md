# REMNANT V5 — Related-Work and Novelty Audit (Initial)

**Status:** Initial scoped audit; not an exhaustive systematic literature review and not a novelty certification.  
**Date:** 2026-12-10  
**Scope:** HTTP shared-cache reuse/request collapsing, tenant/cache-key isolation, per-recipient correctness, progressive response delivery and observability of in-flight followers.

## 1. Preliminary conclusion

The following elements are established and must not be claimed as novel in isolation:

- HTTP caches may collapse concurrent requests and reuse a response for multiple requests when reuse is permitted.
- A cache must respect relevant cache directives and `Vary` dimensions when reusing stored responses.
- Tenant- or user-scoped cache values need corresponding cache-key separation; authorization must still be checked independently.
- Request collapsing has known operational behavior when a response is private or uncacheable, including forwarding queued requests rather than sharing the response.
- Cross-tenant leakage and cache-key confusion are recognized web-cache security risks.

The most defensible candidate contribution in the current REMNANT evidence is therefore **a reproducible, phase-controlled, recipient-level differential evaluation method** for concurrent response reuse, with explicit separation of protocol permission, representation compatibility and application-policy permission; per-recipient expected-body verification; mixed-eligibility cohorts; and conservative evidence grades distinguishing client-visible outcome from native follower registration.

This is a **candidate methodological contribution**, not yet a verified claim of first-of-its-kind novelty. The present search has not established that no prior academic work uses a similar methodology. A systematic scholarly search and comparison against primary papers are still required.

## 2. Sources and relevance

### 2.1 HTTP caching and request collapsing — RFC 9111

Fielding, Nottingham and Reschke, *HTTP Caching*, RFC 9111 (June 2022): https://www.rfc-editor.org/rfc/rfc9111.html

RFC 9111 explicitly describes collapsing concurrent requests after a cache miss and permits a stored response to satisfy multiple requests only when reuse is allowed for those requests. It also specifies `Vary`-based matching and discusses cache poisoning, timing attacks and sensitive information.

**Implication for REMNANT:** Request collapsing itself, response reuse constraints and protocol cache eligibility are not novel. REMNANT's value must be in how heterogeneous recipient eligibility is tested and measured, not in introducing these HTTP concepts. E10 currently keeps HTTP shared-cache eligibility true and varies application-policy eligibility; it does not yet test a protocol-ineligible factorial arm.

### 2.2 Request collapsing operational behavior — Fastly documentation

Fastly, *Request collapsing*: https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/

The documentation describes combining requests for the same object into one origin request, queued followers, and the behavior when the resulting response is uncacheable or private. It documents pass/hit-for-pass behavior and the operational trade-off between reducing origin load and handling requests that cannot share the response.

**Implication for REMNANT:** The queue/follower concept and the need to avoid sharing private or uncacheable responses are known. REMNANT's T1/T2 client-observable barriers and its explicit distinction between client-visible response outcome and internal attachment may provide a useful experimental treatment, but the audit must compare this with academic work and implementation-specific documentation before claiming novelty.

### 2.3 Multi-tenant cache isolation — OWASP Web Cache Security Cheat Sheet

OWASP, *Web Cache Security Cheat Sheet*: https://github.com/OWASP/CheatSheetSeries/blob/master/cheatsheets/Web_Cache_Security_Cheat_Sheet.md

The guidance identifies cross-tenant leakage and cache-key confusion as web-cache risks. It recommends classifying cache values by scope, including tenant or authorization context in keys where content varies, and authorizing before reading protected cached values.

**Implication for REMNANT:** Tenant-aware key partitioning and cross-tenant leakage as a risk are established. The Varnish T1 experiment is a controlled demonstration of a specific deliberately unpartitioned VCL and a tenant-key mitigation, not a novel cache-key technique or evidence of a default product vulnerability.

### 2.4 Adjacent HTTP/3 connection contamination — IETF Internet-Draft

Rajappa, *Mitigating HTTP/3 Connection Contamination in Multi-Tenant and CDN-Fronted Deployments*, draft-rajappa-httpbis-connection-contamination-06 (30 August 2026): https://datatracker.ietf.org/doc/draft-rajappa-httpbis-connection-contamination/

This active individual Internet-Draft discusses HTTP/3 connection coalescing and the risk that connection-level routing state may be reused across origins, with possible cross-tenant leakage, authentication bypass, cache contamination and response-queue interference. It is an Internet-Draft, not an endorsed IETF standard.

**Implication for REMNANT:** This is an adjacent but distinct layer. The draft concerns QUIC/HTTP/3 connection reuse and backend routing keyed from connection-established state; REMNANT's current E10 experiments concern HTTP cache/request-collapse response reuse and application-level recipient eligibility. It demonstrates that multi-tenant coalescing risks are an active topic, so REMNANT must sharply state its different mechanism and not claim broad novelty around "cross-tenant coalescing leakage."

## 3. Novelty boundary matrix

| Candidate claim | Prior-art status from this pass | REMNANT evidence | Safe wording |
|---|---|---|---|
| Request collapsing combines concurrent misses | Established by RFC 9111 and vendor documentation | Implementations exercised in controlled cohorts | Background, not a contribution |
| Cache keys should include tenant context for tenant-scoped data | Established security guidance | Varnish VCL treatment adds tenant header to hash | Configuration-specific mitigation evaluation |
| Cross-tenant cache leakage is a known risk | Established security guidance | Baseline VCL reproduced unauthorized reuse | Reproduction/measurement in a controlled configuration |
| Per-recipient expected-body verification | Not established as novel by this limited search | Oracle validates expected recipient body before safe fallback/partition classification | A component of the proposed evaluation method; novelty unverified |
| Mixed eligible/ineligible followers within one concurrent cohort | Not resolved by this search | E10 mixed and all-ineligible controls | Candidate scenario-design contribution; requires paper comparison |
| Phase-controlled T1/T2 differential evaluation | Not resolved by this search | Valid T1/T2 pilot cells and explicitly invalid/time-out accounting | Candidate experimental methodology; not yet a first claim |
| Native attachment observability separated from response outcome | Not resolved by this search | Trickster AddClient instrumentation and limited positive control | Candidate evidence/measurement contribution; narrow scope |
| Cross-proxy reproducibility with explicit invalid-cell accounting | Not resolved by this search | Varnish, ATS, Trickster pilot; NGINX/selected schedules timed out | Candidate artifact/method contribution; requires prior benchmark comparison |

## 4. Recommended contribution statement (provisional)

> We present a reproducible, phase-controlled differential-testing methodology for evaluating recipient-level correctness during concurrent HTTP response reuse. The methodology constructs mixed-eligibility cohorts, independently checks each recipient's expected representation, and distinguishes protocol cache permission from application-policy permission. It records client-visible response outcomes separately from direct evidence of internal follower registration and preserves unsupported or timed-out schedules as unvalidated rather than treating them as negative correctness results. We demonstrate the methodology across selected proxy configurations and evaluate a tenant-key partitioning mitigation in a controlled Varnish configuration.

This statement describes what the current artifacts support. It deliberately does not claim the first discovery of request-collapsing leakage, a new cache-key strategy, universal product vulnerabilities, or direct follower attachment where only client/origin observations exist.

## 5. Critical gaps before a publication novelty claim

1. **Systematic scholarly search:** Search ACM Digital Library, IEEE Xplore, USENIX, NDSS, IEEE/ACM Transactions, SpringerLink, arXiv and Google Scholar for request collapsing/coalescing, cache concurrency, multi-tenant cache isolation, per-request authorization during collapsed fetches, streaming cache misses, response fanout and proxy waiter instrumentation.
2. **Primary-paper extraction:** For each relevant paper, record threat model, proxy/cache layer, concurrent request model, authorization/tenant semantics, phase timing, recipient-level oracle, implementation coverage, instrumentation and artifacts.
3. **Standards distinction:** Map the exact RFC 9111 requirements relevant to shared-cache reuse, Authorization, `public`, `private`, `no-store`, `Vary` and cache extensions. Do not equate synthetic application eligibility with protocol ineligibility.
4. **Scenario coverage:** Consider adding a separate protocol-ineligible control arm (for example, appropriate Authorization/private behavior) without rewriting the existing E10 application-eligibility experiment. The current experiment cannot support a claim that protocol and application eligibility were both factorially varied.
5. **Independent replication:** Have another researcher run the pinned artifacts and independently verify the analysis and Varnish treatment.
6. **Instrumentation controls:** Randomized paired instrumented/uninstrumented tests and CPU/memory measurement remain absent.
7. **Search reproducibility:** Save query strings, date, databases, inclusion/exclusion criteria and screening decisions in a dedicated review log.

## 6. Search protocol for the next pass

Use combinations of the following exact phrases and synonyms:

- "request collapsing" AND authorization
- "request coalescing" AND cache AND tenant
- "collapsed forwarding" AND cache AND security
- "in-flight request deduplication" AND authorization
- "cache miss coalescing" AND multi-tenant
- "streaming cache" AND request collapsing
- "read while write" AND proxy cache AND security
- "per-request authorization" AND shared cache
- "response fanout" AND proxy AND cache
- "waiter" OR "waiting list" AND reverse proxy cache
- "cache key partitioning" AND tenant isolation

The next audit should prioritize peer-reviewed systems/security papers and artifact-bearing evaluations, then compare implementation docs and standards. A broad web search is not enough to certify novelty.

## 7. Decision

**Current novelty status: defensible candidate methodological contribution; not yet verified as novel.**

The project should proceed with this carefully bounded framing while the systematic literature comparison is completed. If prior work already covers the same methodology, REMNANT should narrow or reposition the contribution rather than overstate originality.
