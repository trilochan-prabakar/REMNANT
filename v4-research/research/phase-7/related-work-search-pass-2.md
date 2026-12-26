# REMNANT V5 — Systematic Related-Work Search, Pass 2

**Search date:** 2026-12-10  
**Status:** Expanded discovery pass; screening and full-text extraction remain in progress.  
**Search surfaces:** Google Scholar-targeted queries (via indexed search), ACM/USENIX publisher pages, RFC Editor, IETF Datatracker, OWASP, vendor documentation, institutional repositories and scholarly indexing services.

## 1. Search strings

The following query families were used:

- `"request collapsing" HTTP cache proxy authorization coalescing`
- `"cache miss coalescing" proxy multi-tenant security`
- `"request coalescing" CDN cache security tenant isolation`
- `"collapsed forwarding" web cache academic research paper`
- `"in-flight request" deduplication reverse proxy cache paper`
- `CDN cache concurrency request coalescing academic systems paper HTTP`
- `"cache stampede" request coalescing web proxy academic paper security`
- `"streaming cache" request collapsing`
- `"per-request authorization" shared cache`
- `"response fanout" proxy cache`

Google Scholar-specific targeted searches were attempted through indexed search results. Direct Google Scholar result pages are not consistently exposed to this research environment, so this is not a complete Scholar export and no claim of exhaustive coverage is made.

## 2. Screened literature and standards

### A. Directly relevant standards and implementation behavior

**RFC 9111 — HTTP Caching (2022).**  
https://www.rfc-editor.org/rfc/rfc9111.html

Section 4 explicitly describes collapsing concurrent requests after a cache miss. A cache can satisfy multiple requests from a stored/storable response only where reuse is permitted for each request; requests that cannot use the returned response must be forwarded separately. The RFC also specifies Vary matching.  
**Relevance:** establishes protocol-level behavior and why eligibility must be evaluated per request. Request collapsing itself is not novel.  
**REMNANT implication:** E10's current application-policy treatment deliberately keeps HTTP shared-cache eligibility true. It is not a full protocol-eligibility factorial experiment.

**Fastly — Request collapsing.**  
https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/

Documents waiting-list attachment, uncacheable/private responses, hit-for-pass and the sequential/concurrent handling of queued requests. The documentation also describes streaming miss: new requests can join after the origin response has begun and receive buffered bytes followed by subsequent stream data while the object remains fresh.  
**Relevance:** directly overlaps with the general concept of joining in-flight response delivery and with phase-dependent behavior. It is implementation documentation, not a peer-reviewed evaluation.  
**REMNANT implication:** T1/T2 phase-controlled observations should not be presented as inventing streaming miss or waiting-list joining. The potential contribution is recipient-policy-aware differential measurement and evidence grading across implementations.

**OWASP Web Cache Security Cheat Sheet.**  
https://github.com/OWASP/CheatSheetSeries/blob/master/cheatsheets/Web_Cache_Security_Cheat_Sheet.md

Identifies sensitive-response exposure, cache-key confusion and cross-tenant leakage, and recommends tenant/authorization-aware keying plus authorization before cache reads.  
**Relevance:** tenant isolation and cache-key partitioning are established security practices.  
**REMNANT implication:** Varnish tenant-key treatment is a measured configuration mitigation, not a new keying algorithm.

**OWASP Web Security Testing Guide — Web Cache Poisoning / Tenant Isolation.**  
https://wstg.owasp.org/latest/4-Web_Application_Security_Testing/02-Configuration_and_Deployment_Management/14-Web_Cache_Poisoning/

Provides a controlled two-tenant testing workflow: establish distinct synthetic records, verify expected origin responses, test within-tenant reuse, then test cross-tenant isolation.  
**Relevance:** the use of two tenants, distinct synthetic content and expected-response verification is already a recognized testing practice.  
**REMNANT implication:** E10 must be differentiated by the concurrent in-flight response cohort, phase barriers, per-recipient oracle and direct-vs-indirect attachment evidence—not by merely using two tenants.

### B. Peer-reviewed or scholarly adjacent work

**Mirheidari et al., “Cached and Confused: Web Cache Deception in the Wild,” USENIX Security 2020, pp. 665–682.**  
https://www.usenix.org/conference/usenixsecurity20/presentation/mirheidari  
https://arxiv.org/abs/1912.10190

Large-scale study of web cache deception across 340 high-profile sites; reports leakage of private information and authentication/authorization tokens, and studies cache behavior across CDN providers.  
**Overlap:** empirical evaluation of cache-mediated information disclosure and configuration-dependent behavior.  
**Difference:** web cache deception/path confusion, not concurrent in-flight request collapsing with mixed eligible/ineligible followers and phase-controlled streaming response delivery.  
**Impact on novelty:** weakens any broad claim that REMNANT is the first empirical study of cache security leakage; does not on its own settle the narrower methodology claim.

**Berto et al., “A Methodology for Web Cache Deception Vulnerability Discovery,” CLOSER 2024.**  
https://www.scitepress.org/publishedPapers/2024/126920/pdf/index.html

Presents a methodology and experimental evaluation for discovering web cache deception, including a web-client-based email-service attack vector.  
**Overlap:** security testing methodology for cache behavior and private-information exposure.  
**Difference:** targets cache deception and URL/path handling rather than recipient-level outcomes in a concurrent collapsed fetch.  
**Impact:** reinforces that “a methodology for cache security testing” alone is too broad to claim as novel.

**Vattani, Chierichetti and Lowenstein, “Optimal Probabilistic Cache Stampede Prevention,” PVLDB 8(8), 2015, pp. 886–897. DOI: 10.14778/2757807.2757813.**  
https://doi.org/10.14778/2757807.2757813  
https://cseweb.ucsd.edu/~avattani/papers/cache_stampede.pdf

Studies cache stampedes caused by concurrent misses and presents optimal probabilistic early-expiration algorithms. It discusses locking and waiting for regeneration as alternatives and their trade-offs.  
**Overlap:** concurrency around cache misses, duplicate work and waiting.  
**Difference:** focuses on preventing stampedes and regeneration scheduling, not HTTP shared-cache recipient authorization, representation correctness or cross-tenant response fanout.  
**Impact:** request concurrency and miss coordination are well-studied; REMNANT must remain focused on recipient correctness/security rather than general coalescing performance.

**Dehghan et al., “On the Analysis of Caches with Pending Interest Tables,” ACM ICN 2015, DOI: 10.1145/2810156.2810161.**  
https://doi.org/10.1145/2810156.2810161

Studies Pending Interest Tables and collapsed forwarding in information-centric networking. A PIT aggregates matching interests while content is in flight.  
**Overlap:** in-flight aggregation/fanout and analysis of cache concurrency.  
**Difference:** NDN Interest/Data architecture rather than HTTP proxy cache semantics and application tenant authorization.  
**Impact:** broad claims about being first to study in-flight aggregation or collapsed forwarding would be untenable. The protocol and recipient policy dimensions distinguish the present scope.

**Doyle, Chase, Gadde and Vahdat, “The Trickle-Down Effect: Web Caching and Server Request Distribution,” Computer Communications 25(4), 2002, pp. 345–356.**  
https://doi.org/10.1016/S0140-3664(01)00406-6  
https://cseweb.ucsd.edu/~vahdat/papers/trickle.pdf

Studies how web caches alter request distributions seen by origin clusters and interior caches.  
**Overlap:** empirical characterization of web caching effects across a content-delivery architecture.  
**Difference:** focuses on request distribution and cache hierarchy, not concurrent recipient-specific security/correctness.

### C. Adjacent contemporary work — distinguish carefully

**Rajappa, “Mitigating HTTP/3 Connection Contamination in Multi-Tenant and CDN-Fronted Deployments,” IETF Internet-Draft.**  
https://datatracker.ietf.org/doc/draft-rajappa-httpbis-connection-contamination/

Describes risks from HTTP/3 connection coalescing when routing is based on connection-established state rather than per-request validation. This is an Internet-Draft/work in progress, not a published RFC or peer-reviewed paper.  
**Overlap:** multi-tenant coalescing, cross-tenant leakage and response-queue interference.  
**Difference:** connection-level HTTP/3/QUIC routing contamination, not HTTP shared-cache request collapsing.  
**Impact:** the manuscript must specify its layer and avoid broad “cross-tenant coalescing security” novelty claims.

**Fastly streaming miss documentation** (above) is a particularly important overlap for the phase-barrier idea. It demonstrates that new requests can join an already-started response stream and receive buffered plus subsequent bytes. This means REMNANT's novelty should not be framed as discovering post-header or mid-stream joining. The research question is whether heterogeneous recipients receive policy- and representation-correct outcomes, and how that can be reproducibly measured.

## 3. Comparison matrix

| Prior work | Concurrency / in-flight aggregation | Tenant or authorization isolation | Streaming / response phase | Per-recipient representation oracle | Direct native follower evidence |
|---|---|---|---|---|---|
| RFC 9111 | Yes, normative collapsing | Protocol reuse rules | Not a phase-controlled experiment | No | No |
| Fastly docs | Yes, waiting lists | Private/uncacheable response behavior | Yes, streaming miss | No general test oracle | Describes waiting list, not a research instrumentation study |
| OWASP WSTG | Not focused on in-flight followers | Yes, two-tenant isolation test | No | Expected origin response comparison | No |
| Cached and Confused (2020) | Not central | Private data leakage | No | Attack-specific validation | No |
| Berto et al. (2024) | Not central | Private data exposure | No | WCD discovery methodology | No |
| Vattani et al. (2015) | Yes, stampede coordination | No HTTP tenant policy | No | No | No |
| Dehghan et al. (2015) | Yes, collapsed forwarding/PIT | Not HTTP application authorization | In-flight content download | No tenant-specific HTTP representation oracle | PIT is intrinsic protocol state, different layer |
| Rajappa I-D | HTTP/3 connection coalescing | Yes, multi-tenant routing | Response-queue interference | Not same HTTP cache oracle | Different layer |

**Important:** “No” means not a focus or not established in the source inspected in this pass. It does not prove the feature is absent from the complete work.

## 4. Updated novelty assessment

### Claims to reject

Do not claim:
- first request collapsing/coalescing system or technique;
- first study of cache stampedes or in-flight aggregation;
- first cache-security testing methodology;
- first demonstration of cross-tenant cache leakage;
- novel tenant-aware cache-key partitioning;
- first streaming cache / mid-response follower joining;
- universal vulnerability in Varnish, ATS, Trickster or NGINX.

### Candidate contribution that remains plausible

A narrower contribution is supportable as a candidate:

> A reproducible differential-testing methodology for evaluating recipient-level representation and application-policy correctness during concurrent HTTP shared-cache response reuse, using mixed-eligibility cohorts, explicit client-observable response-phase barriers, per-recipient expected-body verification, and evidence grades that distinguish response outcomes from directly observed native follower registration.

This formulation is more specific than prior cache deception studies, cache stampede work or NDN collapsed-forwarding analyses. However, the present search has not yet established priority over all prior work on HTTP proxy concurrency, streaming cache misses, authorization-aware response fanout or benchmark/test harnesses.

### Current status

**Defensible candidate contribution; novelty not yet established.** This is not a systematic review suitable for a formal “first” claim. It is a scoped discovery and screening pass. Google Scholar-targeted queries were attempted, but direct Scholar access/export was unavailable through the current search surface.

## 5. Next mandatory review work

1. Obtain and screen full text for the most relevant work, especially papers on HTTP cache security, request collapsing, streaming miss and proxy concurrency.
2. Search ACM DL, IEEE Xplore, USENIX, NDSS, IMC, SIGCOMM, CoNEXT, WWW/The Web Conference and arXiv using synonyms such as collapsed forwarding, request coalescing, single-flight, duplicate suppression, in-flight deduplication, response fanout, waiter, streaming miss and cache fill.
3. Search implementation issue trackers and source code for NGINX, Varnish, ATS and Trickster to identify prior instrumentation/testing approaches. Treat these as implementation evidence, not scholarly priority.
4. Add an explicit protocol-ineligible arm as a separate future experiment if the paper intends to claim a three-dimensional factorial evaluation. Current E10 only varies application eligibility while keeping HTTP cacheability true.
5. Have an independent reviewer screen the search results and independently rerun the pinned artifacts.
6. Record exact database queries, date, inclusion/exclusion criteria and full-text screening decisions before calling the review systematic.

## 6. References

1. Fielding, Nottingham and Reschke. RFC 9111: HTTP Caching. 2022. https://www.rfc-editor.org/rfc/rfc9111.html
2. Fastly. Request collapsing. https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/
3. OWASP. Web Cache Security Cheat Sheet. https://github.com/OWASP/CheatSheetSeries/blob/master/cheatsheets/Web_Cache_Security_Cheat_Sheet.md
4. OWASP. Web Security Testing Guide: Web Cache Poisoning. https://wstg.owasp.org/latest/4-Web_Application_Security_Testing/02-Configuration_and_Deployment_Management/14-Web_Cache_Poisoning/
5. Mirheidari et al. Cached and Confused: Web Cache Deception in the Wild. USENIX Security 2020. https://www.usenix.org/conference/usenixsecurity20/presentation/mirheidari
6. Berto et al. A Methodology for Web Cache Deception Vulnerability Discovery. CLOSER 2024. https://www.scitepress.org/publishedPapers/2024/126920/pdf/index.html
7. Vattani, Chierichetti and Lowenstein. Optimal Probabilistic Cache Stampede Prevention. PVLDB 8(8), 2015. https://doi.org/10.14778/2757807.2757813
8. Dehghan et al. On the Analysis of Caches with Pending Interest Tables. ACM ICN 2015. https://doi.org/10.1145/2810156.2810161
9. Doyle et al. The Trickle-Down Effect: Web Caching and Server Request Distribution. Computer Communications 25(4), 2002. https://doi.org/10.1016/S0140-3664(01)00406-6
10. Rajappa. Mitigating HTTP/3 Connection Contamination in Multi-Tenant and CDN-Fronted Deployments. IETF Internet-Draft. https://datatracker.ietf.org/doc/draft-rajappa-httpbis-connection-contamination/
