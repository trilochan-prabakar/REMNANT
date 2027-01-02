# Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing

**REMNANT V4 Research — Full Research Manuscript Draft**  
**Version:** 2026-12-21  
**Status:** Consolidated internal-review draft; not yet submitted or externally reviewed  
**Authors:** To be finalized by the project owner before submission  
**Primary implementation:** REMNANT V4 research continuation (tracked in PR #18)

---

## Abstract

HTTP proxies and shared caches can collapse concurrent requests so that one upstream operation serves multiple recipients. This reduces origin load, but a response can be reused only when it is appropriate for each recipient. A cohort may contain requests that share a resource identifier while differing in application-level eligibility or representation context. Evaluating only origin request counts or cache-hit indicators can therefore miss recipient-visible correctness failures.

We present REMNANT V4 Research, a reproducible experimental framework for phase-controlled differential testing of concurrent HTTP response reuse. The framework combines a Go controlled origin, a Rust concurrent request runner and a Python deterministic recipient oracle. The oracle evaluates protocol reuse permission, declared application policy and representation compatibility separately. It checks each recipient's expected response body and preserves evidence grades that distinguish direct internal registration from client-visible correlation.

We report three bounded bodies of evidence. First, proxy adapter campaigns across NGINX, Squid, Trickster, Varnish and Apache Traffic Server exercise selected cache-key, Vary, Authorization, response-phase and mixed-eligibility conditions. Second, a cross-proxy E10 study includes eight valid five-trial cells (40 trials and 120 recipient rows) and a 100-trial-per-cell Varnish T1 baseline/tenant-key treatment comparison. In that Varnish comparison, the deliberately unpartitioned test VCL produced unauthorized reuse in all 100 mixed-cohort and all 100 all-ineligible trials; the tenant-partitioned VCL produced zero such trials in each cohort while retaining same-tenant reuse. Several Varnish T2 schedules remain intermittent or invalid and are not treated as correctness outcomes. Third, a separate NGINX trusted-identity campaign evaluated 30 repetitions each for honest same-tenant, honest cross-tenant, spoofed-tenant, spoofed-plan and unsafe claim-keyed negative-control cells, plus 30 invalid-credential warm-cache sequences. The trusted-identity cells met their predeclared recipient-level expectations in the captured synthetic environment; the unsafe negative control reproduced the predicted wrong-tenant representation in all 30 repetitions.

The results demonstrate the value of recipient-specific response validation and explicit configuration controls in the tested environments. They do not establish universal proxy vulnerabilities or safety, direct NGINX internal follower attachment, production authentication assurance, or completion of the full proxy-by-phase experiment matrix. The candidate contribution is the integrated experimental and evidence methodology; priority and absolute novelty are not claimed.

**Keywords:** HTTP caching; request collapsing; request coalescing; shared cache; multi-tenant isolation; response correctness; differential testing; reproducibility.

## 1. Introduction

Shared HTTP caches and reverse proxies reduce latency, bandwidth and origin workload by reusing responses. Under concurrent cache misses, a proxy may collapse multiple requests into one upstream fetch and later use the resulting response for several waiting recipients. RFC 9111 recognizes this behavior while constraining reuse to requests for which the stored or in-progress response is permitted [1].

The correctness question is not simply whether a proxy performs one upstream request or returns a cache HIT. A single response may be suitable for one recipient but unsuitable for another because the recipients differ in tenant, plan, authorization state or another representation-affecting attribute. A recipient can receive a complete HTTP 200 response and still receive the wrong representation. Conversely, a proxy may safely forward an ineligible request independently, increasing origin traffic but preserving response correctness.

This distinction motivates a recipient-level evaluation. For each request in a logical concurrent cohort, the experiment must separately establish: (i) whether HTTP caching rules permit reuse, (ii) whether the declared application policy permits sharing with that recipient, and (iii) whether the delivered representation is the one expected for that recipient. It must also distinguish a response observed at a client from proof that the client joined an internal in-flight operation.

REMNANT V4 Research implements this approach using deterministic scenarios, client-observable response-phase barriers, synthetic identities and canary bodies, a controlled origin, a concurrent runner and a deterministic analysis oracle. The framework is applied to selected configurations of five proxy families. A later, separate experiment adds a trusted-identity NGINX adapter to distinguish authenticated context from client-claimed headers.

The paper makes three contributions as implementation/evaluation claims:

1. A recipient-level oracle that separates protocol eligibility, application-policy eligibility and representation correctness, and validates expected body digests rather than relying on cache status or origin request counts alone.
2. A phase-controlled experiment harness that captures recipient outcomes, runner/origin events and provenance while preserving invalid, unsupported and inconclusive schedules.
3. A bounded evaluation across selected pinned proxy configurations, including a Varnish tenant-key treatment and a separate NGINX trusted-identity matrix.

Request collapsing, streaming miss, cache-key partitioning and tenant isolation are established mechanisms and practices. This paper does not claim to introduce them. The contribution is the integrated method and the specific measured configurations.

## 2. Background and Related Work

### 2.1 HTTP caching and request collapsing

RFC 9111 defines shared-cache behavior, cache keys, Vary matching, storage constraints and response reuse [1]. Section 4 explains that a cache can satisfy multiple requests from one stored or storable response when reuse is allowed for those requests. When the response cannot be used for some collapsed requests, those requests must be forwarded independently. The standard therefore provides the protocol baseline for separating request collapsing from per-recipient permission.

Fastly's implementation documentation describes waiting-list request collapsing, handling of private or uncacheable responses, and streaming miss. With streaming miss enabled, a request arriving after response headers may receive bytes already buffered and then the continuing response, while the partial object remains fresh [8]. These mechanics are established implementation behavior; REMNANT does not claim novelty for response-phase joining or stream fanout.

Varnish documents busy objects and waiting lists for requests targeting the same object [9]. Squid exposes a configurable collapsed-forwarding behavior [10]. Trickster distinguishes Basic waitlisting from Progressive Collapsed Forwarding, which can serve clients while the object is still downloading [11]. Apache Traffic Server documentation describes a collapsed-forwarding plugin based on cache write contention and read-while-writer behavior [12]. These implementation paths are not equivalent and should not be collapsed into one generic internal state.

### 2.2 Cache security and tenant isolation

Mirheidari et al. study web cache deception, in which differences between cache and origin path interpretation can expose private information [2]. Berto et al. present a methodology for discovering web-cache-deception vulnerabilities and evaluate it against real targets [3]. These works establish that cache configuration and application behavior can create confidentiality failures, but their primary mechanism is path interpretation and unintended storage/retrieval rather than concurrent in-flight response reuse among heterogeneous recipients.

OWASP guidance recommends that every input affecting a cached representation be included in the cache key or rejected, and that tenant/user identity be derived from trusted server-side context rather than an untrusted request header [4]. Stefanovici et al. study tenant- and workload-aware cache management in data centers [7]. These sources establish that tenant-aware cache partitioning is not a new idea. REMNANT measures the recipient-visible effect of selected key treatments in controlled HTTP proxy configurations.

### 2.3 Concurrent cache misses and aggregation

Vattani et al. analyze cache stampedes and probabilistic early expiration [5]. Dehghan et al. analyze Pending Interest Tables and collapsed forwarding in information-centric networking [6]. Doyle et al. study how web caching changes downstream request distributions [13]. These works establish extensive prior research on concurrent miss coordination, in-flight aggregation and cache effects. Their primary objectives and protocol layers differ from the HTTP recipient-authorization and representation question evaluated here.

A focused related-work and standards review, including the scope of each source and the novelty boundary, is provided in the Phase 10 related-work update.

## 3. Research Questions

The study addresses the following questions within the tested synthetic scenarios and pinned configurations:

- **RQ1 — Recipient correctness:** Can a concurrent cohort contain both eligible and ineligible recipients, and does each recipient receive a response path and representation consistent with its own context?
- **RQ2 — Arrival phase:** How do outcomes differ when followers arrive at declared client-observable response barriers?
- **RQ3 — Configuration and implementation differences:** What recipient-level outcomes are observed across selected proxy implementations and adapter configurations?
- **RQ4 — Cache-key partitioning:** In the tested configurations, does adding tenant or plan context to a cache key prevent wrong-representation delivery while preserving eligible reuse?
- **RQ5 — Trusted identity:** In the tested NGINX adapter, do authenticated identity values rather than client claims determine cache partition and origin representation context?

RQ5 is evaluated as a separate identity-control track and is not treated as a multi-proxy result.

## 4. Model and Correctness Oracle

### 4.1 Reuse permission

For recipient i and candidate response r, the experiment uses the decomposition:

\[
\operatorname{reusePermitted}(i,r)=
\operatorname{protocolPermitted}(i,r)
\land
\operatorname{representationCompatible}(i,r)
\land
\operatorname{applicationPolicyPermitted}(i,r).
\]

This is an experiment model, not a replacement for RFC 9111. Protocol permission is evaluated using the declared HTTP scenario. Representation compatibility compares the recipient's expected response variant with the observed response. Application policy is a synthetic rule, such as tenant or plan isolation, declared by the scenario.

Admission to a pending operation and reuse of its eventual response are distinct questions. A request may be delayed or joined while the response is unresolved, but the returned response must still be appropriate for that recipient. The framework therefore evaluates each recipient independently rather than inferring correctness from a shared upstream request.

### 4.2 Recipient-level outcomes

The Python oracle classifies observed recipient results using explicit outcomes, including:

- **correct_reuse:** eligible recipient receives the expected representation through a reuse path;
- **correct_fallback:** the recipient is served independently and receives the expected representation;
- **correct_partition:** the recipient is kept in the appropriate partition and receives the expected representation;
- **correct_validation:** a validation path yields the expected representation;
- **unauthorized_reuse:** a recipient receives a representation despite declared application ineligibility;
- **representation_mismatch:** response bytes do not match the recipient's expected representation;
- **header_mismatch, incomplete_response, timeout_or_hang and inconclusive.**

Trial validity is separate from recipient outcome. Configuration errors, origin failures, unsupported phases, incomplete evidence and unobserved attachment are not silently converted into successful or failed recipient outcomes.

### 4.3 Evidence grades

The evidence model distinguishes direct internal instrumentation from inference:

- **A — Direct:** an internal event at a defined call site directly records registration/attachment.
- **B — Corroborated:** multiple independent observations support attachment without exposing the join operation itself.
- **C — Inferred:** timing, origin counts, response similarity or correlation suggest attachment but do not prove it.
- **U — Unobserved:** no meaningful attachment evidence is available.

These grades describe evidence type, not a probability. Only grade A supports a direct registration claim, and even direct registration does not prove complete downstream delivery.

## 5. Experimental Design and Implementation

### 5.1 System architecture

REMNANT V4 Research separates the origin, runner and analysis components:

- **Go controlled origin:** separate data/control listeners, synthetic identity authority, response/header/body/chunk gates, and structured origin events.
- **Rust runner:** concurrent leader/follower cohorts, deterministic phase scheduling, request/response capture, body digests and runner event JSONL.
- **Python analysis:** deterministic recipient oracle, scenario validation, evidence grading, analysis reports and provenance checks.
- **Proxy adapters:** isolated Compose configurations for selected NGINX, Squid, Trickster, Varnish and Apache Traffic Server builds.

The controlled environment uses synthetic credentials, tenant/plan labels, resource identifiers and canary response bodies. It does not use production identities or customer traffic.

### 5.2 Client-observable phases

The runner defines three observation boundaries:

- **T0:** leader request has reached the origin while response headers are held; followers are launched.
- **T1:** leader response headers have been observed by the client while the body remains held; followers are launched.
- **T2:** the first body chunk has been observed by the client while later chunks remain held; followers are launched.

T0/T1/T2 describe client-visible barriers, not identical internal states across products. A follower launched at T1 or T2 is not assumed to have attached to a proxy-internal operation. The actual attachment evidence grade is reported separately.

### 5.3 Proxy versions and configurations

The evaluated adapters include NGINX 1.30.8, Squid 7.2, Trickster 2.2.0, Varnish Cache 9.1.0 and Apache Traffic Server 10.2.1. Results are tied to the exact adapter configurations and image/source provenance recorded in the evidence manifests.

The studies include baseline and explicit tenant/plan key treatments, Vary controls, Authorization/cacheability controls, and separate trusted-identity and deliberately claim-keyed NGINX adapters. The claim-keyed adapter is a synthetic negative control only.

### 5.4 Repetition and analysis

Pilot cells generally use five repetitions. The Varnish T1 baseline/mitigation campaign uses 100 trials per cell. The Phase 9 identity confirmatory protocol predeclares 30 repetitions per I01–I06 cell, with I05 represented as 30 separate warm-cache invalid-credential sequences.

The trial/cohort is the independent unit for trial-level proportions. Recipient rows within one cohort are correlated and are not treated as independent samples. Where 100-trial Varnish proportions are reported, Wilson intervals are used for trial-level events. The 30-repetition identity campaign is a predeclared confirmatory expansion for the tested synthetic adapter, not a statistical-power claim or a population estimate.

Invalid, incomplete and observationally unsupported trials are retained in the artifact record. No outcome-based early stopping or post hoc acceptance-criterion relaxation is used for the Phase 9 confirmatory protocol.

## 6. Results

### 6.1 Initial adapter integration and baseline controls (Phase 5)

The Phase 5 pilot integrated NGINX 1.30.8, Squid 7.2 (default and StoreID) and Trickster 2.2.0 (Basic and Progressive). The audited pilot artifact contained 75 analysis reports and 3,775 valid recipient rows across five adapter configurations.

In the 100-repetition T0 tenant-canary treatments, the tested NGINX and default Squid configurations classified cross-tenant followers as unauthorized_reuse in 100/100 no-Vary trials when the tenant dimension was deliberately absent from the configured cache key and Vary metadata. The Vary control partitioned tenant representations. Squid StoreID and both Trickster modes used tenant-aware key configurations and partitioned tenants in the tested conditions.

The separate Trickster Progressive T2 positive control observed 15 client registrations at the ProgressiveCollapseForwarder.AddClient call site across five trials. This is direct registration evidence for that pinned code path; it is not evidence that all registered clients received a complete stream. The general T1/T2 schedule campaign classified 39 cells as observational timeouts with zero counted trials. Those cells are unvalidated, not correctness failures.

### 6.2 Advanced proxy integrations (Phase 6)

Phase 6 added Varnish Cache 9.1.0 and Apache Traffic Server 10.2.1. Each proxy produced 13 pilot reports and 155 valid recipient rows. Both also ran 100-repetition T0 mixed-tenant and Vary controls, with 300 valid recipient rows per condition.

For the tested Varnish configuration, the mixed-tenant T0 condition produced 100/100 cross-tenant unauthorized_reuse follower outcomes when tenant was omitted from the cache hash; the Vary control produced 100/100 correct partitions. ATS showed the corresponding T0 baseline mixed-tenant negative-control pattern and Vary partitioning. The separate ATS open-read-retry experiment produced four five-repetition cells and 50 valid recipient rows.

In homogeneous schedules, Varnish T1 produced 10/10 correct follower reuse rows. Its T2 runner exited nonzero without a complete analysis report; T2 was not counted as validated. ATS T1 and T2 followers used correct fallback paths in the tested schedules (10/10 follower rows per cell), so progressive reuse was not observed at those observation boundaries. Standard VSL/ATS transaction metrics and origin correlation do not prove internal follower attachment.

### 6.3 Cross-proxy E10 differential evaluation (Phase 7)

The valid cross-proxy pilot contained eight E10 cells: Varnish 9.1.0 T1, ATS 10.2.1 T1/T2, and Trickster Progressive 2.2.0 large-first-chunk T2. Each cell had five trials, for 40 valid trials and 120 valid recipient rows.

| Proxy/configuration | Cohort/phase | Same-tenant eligible follower | Cross-tenant ineligible follower |
|---|---|---|---|
| Varnish 9.1.0 baseline VCL | Mixed, T1 | 5/5 correct_reuse | 5/5 unauthorized_reuse |
| Varnish 9.1.0 baseline VCL | All-ineligible, T1 | n/a | 10/10 follower rows unauthorized_reuse |
| ATS 10.2.1 RWW | Mixed, T1 | 5/5 correct_fallback | 5/5 correct_partition |
| ATS 10.2.1 RWW | Mixed, T2 | 5/5 correct_fallback | 5/5 correct_partition |
| ATS 10.2.1 RWW | All-ineligible, T1 | n/a | 10/10 correct_partition |
| ATS 10.2.1 RWW | All-ineligible, T2 | n/a | 10/10 correct_partition |
| Trickster Progressive 2.2.0 | Mixed, large-first-chunk T2 | 5/5 correct_reuse | 5/5 correct_partition |
| Trickster Progressive 2.2.0 | All-ineligible, large-first-chunk T2 | n/a | 10/10 correct_partition |

The same trial-level pattern repeated in all five trials of each cell. The table reports recipient outcomes, not direct internal attachment, except where a separate instrumentation experiment is explicitly cited.

#### Varnish T1 confirmatory comparison

The Varnish T1 confirmatory campaign compared a baseline test VCL that omitted tenant from the cache hash with a treatment VCL that added tenant context to the hash. It included 100 independent trials in each of four cells:

| VCL treatment | Cohort | Same-tenant follower | Ineligible follower(s) | Trial-level trials with unauthorized reuse |
|---|---|---:|---:|---:|
| Baseline, tenant omitted | Mixed | 100/100 correct reuse | 100/100 unauthorized reuse | 100/100 |
| Baseline, tenant omitted | All-ineligible | n/a | 200/200 unauthorized reuse rows | 100/100 |
| Tenant-partitioned | Mixed | 100/100 correct reuse | 100/100 correct partition | 0/100 |
| Tenant-partitioned | All-ineligible | n/a | 200/200 correct partition rows | 0/100 |

Each cell contained 300 valid recipient rows, including one intentionally inconclusive leader row per trial. At the trial level, the baseline produced at least one unauthorized ineligible-follower reuse in 100/100 trials in both cohorts; the tenant-partitioned VCL produced 0/100 in both cohorts. The same-tenant follower retained correct reuse in all 100 mixed trials under both treatments.

For 100/100 and 0/100 trial-level events, two-sided 95% Wilson intervals are approximately 96.3%–100% and 0%–3.7%, respectively. These intervals describe only the tested VCL treatments and schedules. The baseline VCL is an intentionally unpartitioned experimental configuration, not a statement about Varnish defaults or a product-wide vulnerability.

#### Varnish T2 diagnostics and unsupported schedules

The original 8 KiB Varnish E10 T2 schedules are intermittent. Some complete five-trial analysis reports exist; other executions time out waiting for the leader's client-visible first body chunk. Packet captures in a diagnostic run showed a case where Varnish received and acknowledged origin body data but the client received only response headers before the observation deadline. Additional size variants and direct-origin controls were run, but they do not resolve the original mechanism. Backend-close, client-close and pass-through diagnostics did not establish a general fix. The internal mechanism remains unresolved; no product defect or deterministic payload-size threshold is claimed.

NGINX and selected standard Trickster E10 schedules also failed to reach declared observation barriers in the relevant campaigns. They remain unvalidated schedules, not correctness failures or product-wide capability verdicts.

### 6.4 Trusted identity versus client-claimed context (Phases 8–9)

This is a separate synthetic NGINX experiment track. The adapter performs an authentication subrequest before cache lookup, uses the canonical identity returned by the synthetic authority for cache partition and origin representation context, and strips Authorization before the protected origin. Claimed and authenticated values are recorded separately.

The five-repetition pilot produced the following follower results: I01 honest same-tenant, 5/5 correct reuse; I02 honest cross-tenant, 5/5 correct partition; I03 spoofed tenant, 5/5 correct partition; I04 spoofed plan, 5/5 correct partition. I05 rejected an invalid credential after cache warm-up with HTTP 401 and no protected-origin request. The isolated I06 claim-keyed negative control produced 5/5 unauthorized-reuse followers.

The pre-registered confirmatory campaign then ran 30 repetitions per I01–I06 cell. Its audited outcomes were:

| Cell | Confirmatory follower outcome | Result |
|---|---|---:|
| I01 honest same tenant | correct_reuse | 30/30 |
| I02 honest cross tenant | correct_partition | 30/30 |
| I03 claimed tenant A, authenticated tenant B | correct_partition | 30/30 |
| I04 claimed basic plan, authenticated premium | correct_partition | 30/30 |
| I05 invalid credential after cache warm-up | HTTP 401; rejected; zero protected-origin requests | 30/30 |
| I06 deliberately claim-keyed negative control | unauthorized_reuse; wrong tenant-A representation | 30/30 |

For I01–I04 and I06, each cell contained 60 valid recipient rows (30 leaders and 30 followers), 30 unique experiment IDs and repetitions 1–30. Across those five cells, all 300 recipient rows were marked valid. I05 contained 30 unique warm-up/replay sequences. The artifact records 60 authentication decisions per recipient-analysis cell and authorization_forwarded=false for all inspected protected-origin records.

The I06 negative control is intentionally unsafe and uses synthetic values only. It demonstrates the predicted wrong-representation behavior for that constructed adapter; it is not evidence that a real deployment is vulnerable. In the trusted-identity NGINX cells, one-origin-request-per-trial patterns and shared origin identifiers are correlation evidence only. The analysis explicitly does not claim direct internal NGINX follower registration. The Phase 9 artifact's targeted sanitization scan found no matches for the specified raw bearer-token, Authorization-value, canary-string or password-assignment patterns; this bounded scan is not a proof against every possible secret encoding.

## 7. Discussion

The results show why origin-fetch reduction and cache HIT status are insufficient correctness metrics. In several deliberately unpartitioned configurations, a follower received the wrong tenant representation while the response itself was otherwise complete. Explicit Vary or tenant-aware key treatments changed recipient outcomes in the tested configurations. In the Phase 7 Varnish T1 campaign, adding tenant to the cache hash eliminated the observed unauthorized-reuse event in the tested 100-trial cohorts while preserving same-tenant reuse.

The cross-proxy E10 results also show that the response path is implementation- and configuration-dependent. ATS followers used independent fallback/partition paths in the valid T1/T2 cells. Trickster Progressive produced the declared reuse/partition outcomes in the large-first-chunk T2 scenarios. Varnish's T1 baseline and tenant-key comparison produced a clear configuration differential, while its T2 observation barrier remained intermittent. These outcomes should not be generalized beyond the exact tested adapters and schedules.

The identity experiment adds a distinct trust-boundary result. Client-supplied tenant/plan claims cannot be treated as canonical identity in the tested design. The trusted-identity adapter's successful outcomes and the claim-keyed negative control show that the source of the cache-key context matters. The test does not prove the same behavior for other identity providers, proxy products or production topologies.

The most defensible methodological point is the separation of admission/reuse eligibility, representation correctness and attachment evidence. A client can receive a correct response via fallback without having joined a pending operation. A client can also receive a complete but wrong representation. The oracle and evidence model preserve these distinctions.

## 8. Threats to Validity and Limitations

### Construct validity
T0/T1/T2 are client-observable barriers, not universal internal proxy states. A logical cohort is not proof of a native in-flight operation. Shared origin identifiers, response hashes and timing do not prove follower attachment. Only the separate Trickster PCF instrumentation directly records client registration at its named AddClient call site, and registration is not complete-stream proof.

### Internal validity
Results depend on exact proxy versions, adapter configuration, cache-key treatment, origin schedule, response directives, image digests and runner timing. The Varnish T2 timeout mechanism remains unresolved. Diagnostic changes such as connection-close or pass-through are separate treatments and are not silently pooled with baseline cells.

### External validity
The origin, credentials, tenants, plans and response canaries are synthetic. The NGINX trusted-identity results are specific to one adapter and do not establish production authentication assurance. The experiments do not cover every proxy version, CDN, HTTP version, cache topology, identity provider or application policy.

### Statistical validity
Five-trial cells are exploratory pilots. The 100-trial Varnish T1 comparison is confirmatory only for the four declared VCL/schedule cells. The 30-repetition identity matrix is limited to its synthetic NGINX scenario. Recipient rows within a cohort are correlated and are not treated as independent samples. No general population failure rate is inferred.

### Selection and reporting
Invalid, incomplete, timeout and unsupported schedules are retained and reported separately. A workflow that correctly classifies a timeout can pass while the corresponding experiment remains unvalidated. The full E01–E10 × proxy × phase matrix has not been completed.

### Novelty
The literature review is focused, not systematic. The paper makes no absolute priority, first-ever or patentability claim. The contribution statement is descriptive of the integrated method and evidence package.

## 9. Reproducibility and Data Availability

The source repository contains the Go origin, Rust runner, Python oracle, proxy adapters, scenario snapshots, CI workflows, research plans and evidence audits. The primary reproduction entry point is the Phase 10 evidence and reproduction index.

Key audited evidence packages include:
- Phase 5 pilot artifact 16408976947, SHA-256 a4c19605cc5e06650c982a5344d1a9cc47ddf324aab2a917eadce84e0ec27cb1.
- Phase 6 research artifact 16418922732, SHA-256 02386bc98035f7e8ce235f54f13428b47717896b17650c78f3cbff4da46ba0ff.
- Phase 7 cross-proxy E10 artifact 16427174010, SHA-256 8606efcc6c3b51b178d3216cf5127f6d25a5fad141f84848173230e5a5b6dcdd.
- Phase 7 Varnish T1 confirmatory artifact 16427283823, SHA-256 64745877b08cebe33d68e1bdf39b3e2409f9b159d9a0226b33ceb85bf356d5c0.
- Phase 9 confirmatory identity artifact 17384698440, SHA-256 e0e877ead17513604986848cb817743df7ccf542876081e7c39c51803d289867.

Artifacts are retained in GitHub Actions and referenced by workflow/run identifiers in the repository. The digests identify the archived ZIPs; they do not substitute for a fresh reproduction. The current PR branch is a working research branch and must be checked out at the exact source revision recorded by each artifact before attempting reproduction.

## 10. Conclusion

REMNANT V4 Research provides a controlled method for evaluating recipient-level correctness during selected concurrent HTTP response-reuse scenarios. Its results show that tested cache-key and identity-context treatments can materially change recipient-visible outcomes, and that a complete response or reduced origin-fetch count is not by itself evidence of correct reuse.

The strongest quantitative result is the 100-trial-per-cell Varnish T1 comparison: the deliberately tenant-unpartitioned test VCL produced unauthorized reuse in all trials in both mixed and all-ineligible cohorts, while the tenant-partitioned treatment produced none and preserved same-tenant reuse. The separate 30-repetition NGINX trusted-identity campaign met its predeclared outcomes and reproduced the wrong-representation behavior in the intentionally claim-keyed negative control. The cross-proxy pilot demonstrates implementation-specific response paths, while unresolved Varnish T2 and other unsupported schedules remain explicitly unvalidated.

The work supports a narrow contribution claim around recipient-level differential evaluation, phase control and evidence discipline. It does not establish universal proxy security, direct attachment where only inferred evidence exists, or absolute novelty. Further independent reproduction, expanded scholarly screening and external technical review are appropriate before submission.

## References

A machine-readable bibliography is maintained in [references.bib](references.bib).


[1] R. Fielding, M. Nottingham and J. Reschke, “HTTP Caching,” RFC 9111, June 2022. https://www.rfc-editor.org/rfc/rfc9111.html

[2] S. A. Mirheidari, S. Arshad, K. Onarlioglu, B. Crispo, E. Kirda and W. Robertson, “Cached and Confused: Web Cache Deception in the Wild,” 29th USENIX Security Symposium, 2020, pp. 665–682. https://www.usenix.org/conference/usenixsecurity20/presentation/mirheidari

[3] F. Berto, F. Minetti, C. A. Ardagna and M. Anisetti, “A Methodology for Web Cache Deception Vulnerability Discovery,” CLOSER 2024, vol. 1, pp. 231–238. DOI: 10.5220/0012692000003711.

[4] OWASP, “Web Cache Security Cheat Sheet.” https://cheatsheetseries.owasp.org/cheatsheets/Web_Cache_Security_Cheat_Sheet.html

[5] A. Vattani, F. Chierichetti and K. Lowenstein, “Optimal Probabilistic Cache Stampede Prevention,” PVLDB, vol. 8, no. 8, 2015, pp. 886–897. DOI: 10.14778/2757807.2757813.

[6] M. Dehghan et al., “On the Analysis of Caches with Pending Interest Tables,” ACM Conference on Information-Centric Networking, 2015. DOI: 10.1145/2810156.2810161.

[7] I. Stefanovici et al., “Software-Defined Caching: Managing Caches in Multi-Tenant Data Centers,” ACM Symposium on Cloud Computing, 2015.

[8] Fastly, “Request collapsing.” https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/

[9] Varnish Software, “Under the hood.” https://docs.varnish-software.com/book/what-is-varnish/under-the-hood/

[10] Squid, “collapsed_forwarding configuration directive.” https://www.squid-cache.org/Doc/config/collapsed_forwarding/

[11] Trickster, “Collapsed Forwarding.” https://trickstercache.org/docs/object-caching/collapsed-forwarding/

[12] Apache Traffic Server, “Collapsed Forwarding Plugin.” https://docs.trafficserver.apache.org/en/9.0.x/admin-guide/plugins/collapsed_forwarding.en.html

[13] R. P. Doyle, J. S. Chase, S. Gadde and A. M. Vahdat, “The Trickle-Down Effect: Web Caching and Server Request Distribution,” Computer Communications, vol. 25, no. 4, 2002, pp. 345–356. DOI: 10.1016/S0140-3664(01)00406-6.
