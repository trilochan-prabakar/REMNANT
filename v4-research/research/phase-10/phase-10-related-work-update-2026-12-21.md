# REMNANT V5 — Related-Work and Standards Update

**Review date:** 2026-12-21  
**Purpose:** Phase 10 manuscript update  
**Review type:** Focused source verification and synthesis; not a systematic review, exhaustive database search or proof of priority.

## 1. Executive conclusion

The broad mechanics and security themes around HTTP request collapsing, cache reuse, tenant-aware partitioning and cache-mediated data exposure are established prior art.

The manuscript must not claim to introduce:
- request collapsing, collapsed forwarding, single-flight or waiting-list mechanisms;
- joining an in-flight or partially streamed response;
- cache-key partitioning by tenant or representation-affecting request attributes;
- cache-deception testing or generic cache-security assessment;
- cache-stampede prevention or concurrent miss coordination.

The candidate contribution is narrower: a reproducible experimental method that combines client-observable arrival-phase control, mixed application-eligibility recipient cohorts, independent per-recipient representation oracles, cross-implementation evidence grading, and explicit retention of invalid/unsupported schedules. The available review does not establish that this combination is novel. It is a defensible description of the implementation and measurements, not a priority claim.

## 2. Standards baseline

### RFC 9111 — HTTP Caching

Fielding, Nottingham and Reschke, *HTTP Caching*, RFC 9111, June 2022.  
Primary source: https://www.rfc-editor.org/rfc/rfc9111.html

Sections 2–4 describe cache keys, Vary matching, shared-cache behavior, authenticated requests, response reuse and collapsing requests. Section 4 explicitly recognizes that a cache may satisfy multiple requests from one stored/storable response when reuse is permitted for each request. It also explains that requests for which the response cannot be reused must be forwarded separately.

**Implication:** collapsing is established protocol context. The research question is not whether collapsing exists, but how a tested implementation/configuration handles heterogeneous recipient eligibility and whether each recipient receives the expected representation. Application authorization policy and representation correctness remain distinct from the protocol's cache-reuse rules.

RFC 9111 §3.5 also constrains shared-cache reuse of responses to requests containing Authorization. Explicit response directives can permit shared storage/reuse subject to the RFC's requirements. The manuscript must not simplify this into “Authorization always prevents shared caching.”

### RFC 9110 — HTTP Semantics

Fielding et al., *HTTP Semantics*, RFC 9110, June 2022.  
Primary source: https://www.rfc-editor.org/rfc/rfc9110.html

Use RFC 9110 for general request/response semantics and representation metadata. RFC 9111 remains the primary caching reference. Do not attribute application-specific tenant policy to HTTP semantics.

## 3. Security guidance

### OWASP Web Cache Security Cheat Sheet

https://cheatsheetseries.owasp.org/cheatsheets/Web_Cache_Security_Cheat_Sheet.html

The guidance emphasizes complete cache-key design, ensuring response-affecting inputs are represented or rejected, deriving tenant/user identity from trusted server-side context rather than untrusted request values, and avoiding storage of sensitive responses where inappropriate.

**Overlap:** tenant-aware cache partitioning and trusted identity derivation are established security recommendations.

**REMNANT distinction:** the experiments measure recipient-visible outcomes under explicit synthetic configurations and compare baseline and partitioned treatments. They do not invent tenant-aware cache keys or establish that a client-provided header is a trustworthy authorization boundary.

### OWASP Web Security Testing Guide — Web Cache Poisoning

https://owasp.org/www-project-web-security-testing-guide/

The WSTG includes cache-related testing guidance. Two-identity comparisons and response validation are recognized test techniques. The manuscript should therefore emphasize the concurrent in-flight cohort, controlled phase barriers, recipient-specific response oracle and evidence-grade model rather than claiming that two-tenant testing itself is new.

## 4. Peer-reviewed and scholarly adjacent work

### Mirheidari et al. — Web Cache Deception

Seyed Ali Mirheidari, Sajjad Arshad, Kaan Onarlioglu, Bruno Crispo, Engin Kirda and William Robertson. “Cached and Confused: Web Cache Deception in the Wild.” *29th USENIX Security Symposium*, 2020, pp. 665–682.  
https://www.usenix.org/conference/usenixsecurity20/presentation/mirheidari  
https://arxiv.org/abs/1912.10190

The study evaluates web cache deception across high-profile sites and reports exposure of private information and authentication/authorization tokens. Its threat mechanism is cache/origin path interpretation mismatch, rather than concurrent in-flight request reuse among a mixed-eligibility recipient cohort.

**Overlap:** empirical cache-security research, unauthorized data exposure, and configuration-dependent cache behavior.

**Difference:** path confusion and unintended storage/retrieval, not phase-controlled request collapsing and per-recipient follower representation correctness.

**Impact:** a claim such as “the first empirical methodology for cache security” is untenable.

### Berto et al. — Web Cache Deception Vulnerability Discovery

Filippo Berto, Francesco Minetti, Claudio A. Ardagna and Marco Anisetti. “A Methodology for Web Cache Deception Vulnerability Discovery.” *Proceedings of the 14th International Conference on Cloud Computing and Services Science (CLOSER 2024)*, vol. 1, pp. 231–238. DOI: 10.5220/0012692000003711.  
https://www.scitepress.org/PublishedPapers/2024/126920/  
https://doi.org/10.5220/0012692000003711

This work presents a methodology for discovering web-cache-deception vulnerabilities and evaluates it against real-world targets, including a web-client-based email attack vector.

**Overlap:** automated methodology for testing cache-related security behavior.

**Difference:** the focus is web cache deception and application/cache interpretation, not recipient-level outcomes in a concurrent collapsed fetch.

**Impact:** “a methodology for cache security testing” is too broad to serve as the novelty claim.

### Vattani, Chierichetti and Lowenstein — Cache Stampede Prevention

Andrea Vattani, Flavio Chierichetti and Keegan Lowenstein. “Optimal Probabilistic Cache Stampede Prevention.” *Proceedings of the VLDB Endowment*, 8(8), 2015, pp. 886–897. DOI: 10.14778/2757807.2757813.  
https://doi.org/10.14778/2757807.2757813  
https://cseweb.ucsd.edu/~avattani/papers/cache_stampede.pdf

The paper studies concurrent cache expiration and regeneration, including probabilistic early expiration and alternatives involving coordination/waiting.

**Overlap:** concurrent misses, duplicate work and coordination around an in-flight regeneration.

**Difference:** stampede prevention and regeneration scheduling, rather than HTTP recipient authorization or representation correctness.

**Impact:** do not claim novelty for concurrent miss coordination or waiting.

### Dehghan et al. — Pending Interest Tables and Collapsed Forwarding

Mostafa Dehghan et al. “On the Analysis of Caches with Pending Interest Tables.” *Proceedings of the 2nd ACM Conference on Information-Centric Networking*, 2015. DOI: 10.1145/2810156.2810161.  
https://doi.org/10.1145/2810156.2810161

The work analyzes aggregation of matching interests through Pending Interest Tables in information-centric networking.

**Overlap:** in-flight request aggregation and content fanout.

**Difference:** NDN Interest/Data forwarding, not HTTP shared-cache semantics and application-level tenant authorization.

**Impact:** broad claims about being first to study in-flight aggregation or collapsed forwarding are not defensible.

### Doyle, Chase, Gadde and Vahdat — Web Cache Request Distribution

Ronald P. Doyle, Jeffrey S. Chase, Syam Gadde and Amin M. Vahdat. “The Trickle-Down Effect: Web Caching and Server Request Distribution.” *Computer Communications*, 25(4), 2002, pp. 345–356. DOI: 10.1016/S0140-3664(01)00406-6.  
https://doi.org/10.1016/S0140-3664(01)00406-6

This work studies how web caching changes the request stream seen by downstream servers and caches.

**Overlap:** empirical characterization of caching effects on request distribution.

**Difference:** request-distribution and cache-hierarchy behavior rather than per-recipient authorization/representation outcomes in a concurrent cohort.

### Stefanovici et al. — Multi-Tenant Data-Center Caching

Ioan Stefanovici, Eno Thereska, Greg O’Shea, Bianca Schroeder, Hitesh Ballani, Thomas Karagiannis, Antony Rowstron and Tom Talpey. “Software-Defined Caching: Managing Caches in Multi-Tenant Data Centers.” *ACM Symposium on Cloud Computing (SoCC)*, 2015.  
https://www.microsoft.com/en-us/research/publication/software-defined-caching-managing-caches-in-multi-tenant-data-centers/

Moirai studies tenant- and workload-aware management of distributed data-center caches, including isolation and QoS objectives.

**Overlap:** multi-tenant cache management and isolation.

**Difference:** storage/data-center cache resource management, not HTTP reverse-proxy request collapsing or per-recipient HTTP representation delivery.

**Impact:** tenant-aware caching is an established systems concern; REMNANT's scope is the HTTP proxy response path.

## 5. Primary implementation documentation

Vendor documentation is useful for mapping the tested mechanisms but is not peer-reviewed research. The manuscript must label it accordingly.

| Source | Established behavior relevant to the paper | Manuscript use |
|---|---|---|
| Fastly, [Request collapsing](https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/) | Waiting-list request collapsing, private/uncacheable response handling, hit-for-pass and streaming-miss behavior | Establishes that response-phase joining and delivery of buffered plus continuing stream data are known mechanisms |
| Varnish, [Under the hood](https://docs.varnish-software.com/book/what-is-varnish/under-the-hood/) | Busy objects and waiting lists group requests for the same object | Background for Varnish's coalescing architecture |
| Squid, [collapsed_forwarding](https://www.squid-cache.org/Doc/config/collapsed_forwarding/) | Configurable collapsing of concurrent potentially cacheable requests before response cacheability is known | Version/configuration-specific capability context |
| Trickster, [Collapsed Forwarding](https://trickstercache.org/docs/object-caching/collapsed-forwarding/) | Basic waitlist and Progressive Collapsed Forwarding distinctions | Explains why waitlist and progressive modes are not interchangeable |
| Apache Traffic Server, [Collapsed Forwarding Plugin](https://docs.trafficserver.apache.org/en/9.0.x/admin-guide/plugins/collapsed_forwarding.en.html) | Plugin uses cache open-write behavior and read-while-writer to coordinate waiting requests | Distinguishes a plugin path from the core ATS behaviors tested in this repository |

Fastly's documentation is particularly important: it explicitly describes requests joining an ongoing response after headers and receiving buffered bytes plus the continuing stream when streaming miss is enabled. REMNANT must not claim this mechanism as new.

## 6. Refined contribution statement

Recommended wording:

> We implement and evaluate a reproducible, recipient-level differential-testing methodology for concurrent HTTP response reuse. The method combines client-observable arrival-phase control, mixed application-eligibility cohorts, recipient-specific expected-representation checks, and explicit evidence grades that separate response observations from direct internal follower-registration evidence. We apply the method to selected pinned proxy configurations and separately evaluate trusted-identity partitioning in a synthetic Nginx adapter.

This is a description of the implemented method and evaluated scope. It is **not** a claim of first-ever request collapsing research, a new cache algorithm, a newly discovered universal proxy vulnerability, or proof of absolute novelty.

## 7. Remaining literature limitations

- This is a focused update, not a reproducible systematic review with database exports, screening flow, inclusion/exclusion criteria and dual-reviewer adjudication.
- Search indexing does not guarantee exhaustive coverage of ACM, IEEE, USENIX, NDSS, Springer, arXiv or dissertations.
- The CLOSER and USENIX papers were located through publisher/conference sources; the review uses their stated scope and abstracts/available text, not a claim that every section of every candidate source was exhaustively compared.
- Product documentation changes over time. The paper should preserve access dates and, where possible, archive exact versions used for implementation mapping.
- Novelty remains a hypothesis requiring further scholarly screening and independent expert review.

## 8. References for manuscript

1. Fielding, R., Nottingham, M., and Reschke, J. *HTTP Caching*. RFC 9111, 2022. https://www.rfc-editor.org/rfc/rfc9111.html
2. Fielding, R. et al. *HTTP Semantics*. RFC 9110, 2022. https://www.rfc-editor.org/rfc/rfc9110.html
3. Mirheidari, S. A. et al. “Cached and Confused: Web Cache Deception in the Wild.” USENIX Security 2020, 665–682. https://www.usenix.org/conference/usenixsecurity20/presentation/mirheidari
4. Berto, F., Minetti, F., Ardagna, C. A., and Anisetti, M. “A Methodology for Web Cache Deception Vulnerability Discovery.” CLOSER 2024, 231–238. DOI: 10.5220/0012692000003711.
5. Vattani, A., Chierichetti, F., and Lowenstein, K. “Optimal Probabilistic Cache Stampede Prevention.” PVLDB 8(8), 2015, 886–897. DOI: 10.14778/2757807.2757813.
6. Dehghan, M. et al. “On the Analysis of Caches with Pending Interest Tables.” ACM ICN 2015. DOI: 10.1145/2810156.2810161.
7. Doyle, R. P., Chase, J. S., Gadde, S., and Vahdat, A. M. “The Trickle-Down Effect: Web Caching and Server Request Distribution.” Computer Communications 25(4), 2002, 345–356. DOI: 10.1016/S0140-3664(01)00406-6.
8. Stefanovici, I. et al. “Software-Defined Caching: Managing Caches in Multi-Tenant Data Centers.” ACM SoCC 2015.
9. OWASP. *Web Cache Security Cheat Sheet*. https://cheatsheetseries.owasp.org/cheatsheets/Web_Cache_Security_Cheat_Sheet.html
10. Fastly. *Request collapsing*. https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/
11. Varnish Software. *Under the hood*. https://docs.varnish-software.com/book/what-is-varnish/under-the-hood/
12. Squid. *collapsed_forwarding configuration directive*. https://www.squid-cache.org/Doc/config/collapsed_forwarding/
13. Trickster. *Collapsed Forwarding*. https://trickstercache.org/docs/object-caching/collapsed-forwarding/
14. Apache Traffic Server. *Collapsed Forwarding Plugin*. https://docs.trafficserver.apache.org/en/9.0.x/admin-guide/plugins/collapsed_forwarding.en.html
