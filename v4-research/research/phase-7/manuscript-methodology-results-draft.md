# REMNANT V5 — Manuscript Draft: Methodology and Results

**Status:** Working manuscript sections; not submission-ready.  
**Evidence cut-off:** 2026-12-10.  
**Experiment source revision:** `43ad43857ea6b64ae530bb4a7c135d4fa5dae08b`.  
**Primary evidence record:** [Phase 7 closeout and evidence audit](phase-7-closeout-2026-12-10.md).

> **Claim boundary.** This draft reports the exact pinned builds, configurations, synthetic scenarios and observation barriers in the retained artifacts. It does not claim that every proxy/phase cell was valid, that client-visible response similarity proves internal request attachment, or that a tested configuration represents a product default.

## Working title

**Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing**

## 1. Methodology

### 1.1 Experimental objective and research questions

The study evaluates how HTTP proxy configurations handle concurrent requests from recipients with heterogeneous application-level eligibility, and whether each recipient receives a representation appropriate to its own request context. The central unit of correctness is the recipient response, not the number of upstream requests alone.

The Phase 7 experiments address four questions:

- **RQ1 — Per-recipient divergence:** Can eligible and ineligible recipients in one logical request cohort receive different, policy-appropriate response paths?
- **RQ2 — Arrival phase:** How do outcomes differ when followers arrive at declared client-visible response barriers?
- **RQ3 — Implementation differences:** What recipient-level outcomes are observed across the tested proxy implementations and adapter configurations?
- **RQ4 — Cache-key partitioning:** In the tested Varnish configuration, does adding a tenant context to the cache key prevent cross-tenant reuse while retaining eligible same-tenant reuse?

These questions are evaluated only for the scenarios and configurations actually executed. They are not universal statements about all proxy deployments.

### 1.2 Eligibility and correctness model

For recipient (i) and candidate response (r), the experiment decomposes reuse permission into three independently evaluated dimensions:

[
\operatorname{reusePermitted}(i,r)=
\operatorname{protocolPermitted}(i,r)
\land \operatorname{representationCompatible}(i,r)
\land \operatorname{applicationPolicyPermitted}(i,r)
]

Protocol eligibility concerns HTTP shared-cache rules and response/request directives. Representation compatibility concerns whether the response variant is correct for the recipient's request context. Application-policy eligibility represents the synthetic tenant-isolation rule used in these experiments. Tenant isolation is an experiment policy input; it is not presented as a universal HTTP directive.

The Phase 7 E10 scenarios deliberately keep the response HTTP shared-cache eligible (`Cache-Control: public, max-age=60)) while varying application eligibility by tenant. This isolates application-policy eligibility from HTTP shared-cache eligibility. It does **not** constitute a protocol-ineligible factorial treatment.

The deterministic oracle evaluates each recipient independently. It checks the recipient-specific expected body digest before classifying an independently fetched response as a safe partition or fallback. A body from another tenant that does not match the recipient's expected representation is classified as `representation_mismatch`, rather than being accepted merely because it came from a distinct origin request. Reuse by an application-ineligible recipient is classified as `unauthorized_reuse`.

### 1.3 Scenario design and phase barriers

The core scenario is E10, a synthetic concurrent cohort containing one leader and two followers.

- **Mixed cohort:** the leader and one follower share a tenant context; the second follower belongs to a different tenant and is application-ineligible under the tenant-isolation policy.
- **All-ineligible cohort:** the leader belongs to one tenant, while both followers belong to distinct other tenants; both followers are application-ineligible.
- **Representation control:** each tenant context selects a deterministic recipient-specific chunk sequence. The oracle derives the expected complete-body SHA-256 for each recipient.
- **Response eligibility:** the origin response is explicitly marked shareable for the HTTP shared-cache dimension. The experiment therefore tests application-policy and representation handling without conflating them with `private` or `no-store` behavior.

The runner uses declared client-observable phase barriers. T1 denotes that leader response headers have been observed by the client while the body remains held. T2 denotes that the first body chunk has been observed while later chunks remain held. These labels describe the experiment's observation boundaries; they do not imply identical internal proxy states or prove that a follower attached to an internal in-flight operation.

The valid Phase 7 cross-proxy pilot comprised:
- Varnish 9.1.0: mixed E10 T1 and all-ineligible T1.
- Apache Traffic Server 10.2.1: mixed and all-ineligible E10 at T1 and T2.
- Trickster Progressive 2.2.0: mixed and all-ineligible large-first-chunk E10 at T2.

The complete E01–E10 matrix was not repeated in Phase 7. NGINX and selected standard Trickster E10 schedules were attempted in the progressive-validation campaign but did not reach the declared observation barriers; they are reported as observational timeouts, not correctness failures or capability verdicts.

### 1.4 Proxy configurations and mitigation treatment

The cross-proxy pilot used the pinned adapter builds and configurations recorded in the campaign provenance manifests. The confirmatory Varnish experiment compared two VCL configurations:

1. **Baseline test VCL:** tenant context is omitted from the cache hash.
2. **Tenant-partitioned VCL:** `X-Remnant-Context-Tenant` is added to `vcl_hash`, while the host and URL hash inputs are retained.

The baseline is a deliberately unpartitioned experimental configuration, not a claim about Varnish's default configuration. The treatment isolates the effect of adding the tenant context to the cache key within the tested VCL. Both arms retain the experiment's declared HTTP cacheability and other controlled behavior.

### 1.5 Repetitions, unit of analysis and statistical method

Each valid cross-proxy pilot cell used five independent trials. The Varnish T1 confirmatory campaign used 100 independent trials in each of four cells: mixed/baseline, all-ineligible/baseline, mixed/tenant-partitioned and all-ineligible/tenant-partitioned.

A trial, not an individual recipient row, is the independent statistical unit. Recipient outcomes within one cohort are correlated by design and are not counted as independent observations. For the confirmatory Varnish comparison, the primary trial-level event is whether at least one application-ineligible follower experienced unauthorized reuse in that trial. Proportions are accompanied by two-sided 95% Wilson score intervals.

The five-trial cross-proxy pilot is descriptive. A 5/5 or 0/5 observation has a wide two-sided 95% Wilson interval (approximately 56.6%–100% and 0%–43.4%, respectively); it is not treated as a precise population estimate. The 100-trial confirmatory intervals apply only to the tested Varnish T1 VCL conditions.

### 1.6 Instrumentation and attachment evidence

The study distinguishes client-visible behavior from internal follower registration. In Trickster Progressive, a version-pinned instrumentation point emitted a registration event at the `ProgressiveCollapseForwarder.AddClient` call site after incrementing the active-client count. This is direct evidence that the call site registered a client; it is not proof of complete downstream stream delivery.

A separate homogeneous large-first-chunk T2 positive-control comparison was run with five repetitions per arm, instrumented and uninstrumented. The two arms had identical recipient-oracle outcome counts: 10 `correct_reuse` follower rows and five intentionally inconclusive leader rows. Median first-chunk latency was 1 ms for leaders and followers in both arms. Median leader elapsed time was 16 ms uninstrumented and 18 ms instrumented; median follower elapsed time was 3 ms in both arms. The executions were sequential rather than randomized/paired, and CPU/memory overhead was not measured. These results support narrow functional outcome equivalence for this positive control only.

For Varnish and ATS, available VSL/transaction/cache metrics and client/origin correlation did not expose a direct follower-registration event. Origin request counts, matching response hashes and client timing are not treated as proof of internal attachment.

### 1.7 Validity and evidence handling

A cell is included in the valid-results tables only when the campaign produced complete runner evidence and a deterministic analysis report. Invalid, incomplete and observational-timeout cells are preserved separately. In particular, partial Varnish T2 trial files are not promoted into a valid cell. Workflow success indicates that the workflow completed its declared validation/classification and artifact steps; it does not mean every scheduled experiment passed.

The retained artifacts include scenario snapshots, recipient results, analysis reports, runner/origin JSONL, provenance manifests, Compose logs and image references. Artifact IDs and SHA-256 digests are listed in the Phase 7 closeout. Reproduction must use the exact source revision and preserve the invalid/timeout classifications.

## 2. Results

### 2.1 Cross-proxy pilot

Eight valid E10 pilot cells were completed, each with five independent trials and 15 recipient rows (one leader and two followers per trial): 40 trials and 120 recipient rows in total. All 120 recipient rows received valid deterministic oracle classifications. The leader's `inconclusive` classification is intentional and is not counted as a failure or successful follower outcome.

| Proxy / cell | Same-tenant eligible follower | Cross-tenant ineligible follower(s) | Interpretation |
|---|---|---|---|
| Varnish — mixed E10 T1 | 5/5 `correct_reuse` | 5/5 `unauthorized_reuse` | Unauthorized cross-tenant reuse in the tested baseline VCL. |
| Varnish — all-ineligible T1 | n/a | 10/10 follower rows `unauthorized_reuse` | Both ineligible followers reused in each of five trials. |
| ATS — mixed E10 T1 | 5/5 `correct_fallback` | 5/5 `correct_partition` | Both followers received recipient-correct outcomes; progressive reuse was not observed. |
| ATS — mixed E10 T2 | 5/5 `correct_fallback` | 5/5 `correct_partition` | Same recipient-level pattern at T2. |
| ATS — all-ineligible T1 | n/a | 10/10 `correct_partition` | Both ineligible followers received independently fetched, recipient-correct representations. |
| ATS — all-ineligible T2 | n/a | 10/10 `correct_partition` | Same partition pattern at T2. |
| Trickster Progressive — mixed large-first-chunk T2 | 5/5 `correct_reuse` | 5/5 `correct_partition` | Eligible reuse and ineligible partitioning diverged within the cohort. |
| Trickster Progressive — all-ineligible large-first-chunk T2 | n/a | 10/10 `correct_partition` | Both ineligible followers were partitioned. |

The `correct_fallback` and `correct_partition` labels distinguish response paths; both require the recipient-specific representation to match. These pilot observations are configuration- and phase-specific. The 5-trial sample is not used to claim stable population rates.

### 2.2 Varnish T1 confirmatory baseline-versus-mitigation experiment

The confirmatory campaign comprised four cells with 100 independent trials per cell and 300 recipient rows per cell (one leader and two followers). It therefore contains 400 trials and 1,200 recipient rows. The 100 leader rows per cell were intentionally inconclusive; follower outcomes and trial-level unauthorized-reuse events were evaluated separately.

| VCL / cohort | Same-tenant eligible follower | Ineligible follower outcomes | Origin requests per trial |
|---|---:|---:|---:|
| Baseline, mixed | 100/100 `correct_reuse` | 100/100 `unauthorized_reuse` | 1 |
| Baseline, all-ineligible | n/a | 200/200 `unauthorized_reuse` | 1 |
| Tenant-partitioned, mixed | 100/100 `correct_reuse` | 100/100 `correct_partition` | 2 |
| Tenant-partitioned, all-ineligible | n/a | 200/200 `correct_partition` | 3 |

At the trial level, at least one ineligible follower experienced unauthorized reuse in 100/100 baseline mixed trials and 100/100 baseline all-ineligible trials. No such event occurred in 100/100 tenant-partitioned mixed trials or 100/100 tenant-partitioned all-ineligible trials.

| Trial-level condition | Observed rate | Two-sided 95% Wilson interval |
|---|---:|---:|
| Baseline mixed: at least one unauthorized ineligible reuse | 100/100 (100%) | 96.3%–100% |
| Baseline all-ineligible: at least one unauthorized ineligible reuse | 100/100 (100%) | 96.3%–100% |
| Tenant-partitioned mixed: any unauthorized ineligible reuse | 0/100 (0%) | 0%–3.7% |
| Tenant-partitioned all-ineligible: any unauthorized ineligible reuse | 0/100 (0%) | 0%–3.7% |

The same-tenant eligible follower retained correct reuse in all 100 mixed trials under both VCL configurations. The origin-request count increased from one to two per mixed trial and from one to three per all-ineligible trial under tenant partitioning, consistent with independent fetches for ineligible tenants in this controlled setup.

The result supports a narrow configuration-specific conclusion: omitting tenant context from the tested VCL cache hash permitted cross-tenant reuse in these scenarios; adding the tenant context to the cache hash eliminated the observed unauthorized reuse while preserving same-tenant eligible reuse. It does not establish a universal Varnish vulnerability, nor does it describe the default Varnish configuration.

### 2.3 Instrumentation positive control

Across five homogeneous Trickster Progressive T2 trials, 10 follower registrations were observed at the instrumented `AddClient` call site, with both followers registered before the relevant origin gate release in every trial. The matched instrumented/uninstrumented positive-control arms had identical recipient-oracle outcomes (10 correct-reuse follower rows and five intentionally inconclusive leader rows per arm).

Median first-chunk latency was 1 ms in both arms for leaders and followers. Median elapsed time was 16 ms versus 18 ms for leaders (uninstrumented versus instrumented), and 3 ms versus 3 ms for followers. The small sequential sample, lack of randomized pairing and absence of CPU/memory measurement prevent a general instrumentation-overhead conclusion.

### 2.4 Invalid and observationally unsupported cells

The Phase 7 Varnish mixed and all-ineligible E10 T2 campaigns did not produce complete analysis reports. The mixed cell aborted during trial 3 after two trials completed; the all-ineligible cell aborted during trial 4 after three trials completed. Both failures occurred while waiting for the leader's client-visible first body chunk before releasing T2 followers. The evidence establishes a repeated barrier/observation failure in those executions; its root cause remains unresolved. Partial trial files are excluded from valid trial and recipient totals.

The progressive-validation artifact records 12 E10 schedule cells as `observational_schedule_timeout`: four NGINX, four Trickster Basic and four standard Trickster Progressive mixed/all-ineligible T1/T2 cells. Each has zero counted trials. These cells are unvalidated, not correctness failures and not proof that the products are universally incapable of the tested behavior. The separate Trickster Progressive large-first-chunk T2 cells did complete and are included in the pilot table.

### 2.5 Aggregate executed sample

| Evidence group | Valid trials | Recipient rows | Scope |
|---|---:|---:|---|
| Cross-proxy E10 pilot | 40 | 120 | Eight five-trial cells |
| Varnish T1 confirmation | 400 | 1,200 | Four 100-trial cells |
| **Total** | **440** | **1,320** | Valid E10 cells only |

The homogeneous Trickster instrumentation comparison is a separate positive-control experiment and is not included in this E10 total. Invalid Varnish T2 partial trials and observational-timeout cells are also excluded.

## 3. Discussion — preliminary interpretation

The results show why aggregate cache efficiency is insufficient as a correctness measure. In the tested baseline Varnish VCL, one logical mixed cohort included a same-tenant eligible follower that reused correctly and a cross-tenant ineligible follower that reused without authorization. The tenant-partitioned VCL changed the cache-key boundary: it preserved eligible same-tenant reuse while directing ineligible followers to recipient-correct independent paths in the tested controls.

The ATS and Trickster Progressive pilot cells illustrate different response-path outcomes under their tested adapter configurations. ATS followers received correct fallback/partition outcomes in the valid T1/T2 cells, while the completed Trickster Progressive large-first-chunk T2 controls showed eligible reuse alongside ineligible partitioning. These observations should not be interpreted as a universal ranking of products: the proxies expose different mechanisms, the schedules are not identical internal states, and the pilot repetitions are limited.

The Trickster instrumentation result provides a useful example of how native call-site evidence can strengthen an attachment claim. It also demonstrates the need to keep the claim narrow: registration is not complete delivery, and the instrumented positive control does not upgrade the separate uninstrumented mixed-cohort result.

## 4. Limitations and threats to validity

1. **Construct validity:** T1 and T2 are client-visible observation barriers, not guaranteed equivalent internal proxy states. A client-observable cohort does not prove internal coalescing or follower attachment.
2. **Scenario scope:** Phase 7 evaluated selected E10 mixed/all-ineligible controls, not the complete E01–E10 matrix or every HTTP caching directive combination.
3. **Configuration dependence:** Cache-key composition, Vary handling, Authorization treatment, buffering, header timing and adapter settings affect outcomes. The Varnish confirmatory baseline was intentionally configured without tenant in its cache hash.
4. **External validity:** The study uses synthetic tenants, requests, representations and origin responses. Production traffic and deployment-specific policy are not represented.
5. **Sample size:** Cross-proxy pilot cells have five trials each. Only the Varnish T1 baseline/mitigation comparison has 100 trials per cell. Its intervals apply to those tested configurations only.
6. **Instrumentation:** The Trickster overhead comparison was sequential, not randomized or paired; CPU and memory overhead were not measured. Varnish and ATS internal attachment remained unobserved with available instrumentation.
7. **Unvalidated cells:** Varnish T2 and selected NGINX/Trickster schedules timed out at declared observation barriers. Their outcomes are not silently treated as passes or product failures.
8. **Oracle scope:** The deterministic oracle checks recipient-specific body digests and existing status/header/completion rules. It is not a formal proof of complete HTTP conformance.
9. **Standards/policy separation:** The E10 treatment isolates application-level tenant policy while keeping HTTP shared-cache eligibility true. It does not test every protocol-ineligible response treatment.

## 5. Reproducibility and evidence references

The full evidence inventory, workflow IDs, artifact IDs, SHA-256 digests, invalid-cell accounting and reproduction sequence are maintained in [Phase 7 closeout and evidence audit](phase-7-closeout-2026-12-10.md). The experiment source revision is `43ad43857ea6b64ae530bb4a7c135d4fa5dae08b`.

Primary artifacts:
- [Cross-proxy E10 campaign](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994176) — artifact ID `16427174010`.
- [Progressive validation and timeout accounting](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994131) — artifact ID `16428369183`.
- [Trickster PCF instrumentation positive control](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994044) — artifact ID `16427489206`.
- [Varnish T1 100-trial confirmatory controls](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595969027) — artifact ID `16427283823`.

## 6. Work required before submission

- Complete and document a targeted related-work search on HTTP request collapsing/coalescing, cache-key isolation, multi-tenant cache correctness, progressive response delivery and proxy-native waiter instrumentation.
- Independently rerun or independently audit the retained confirmatory artifact and the analysis script from the pinned source revision.
- Decide whether to extend the protocol-ineligible factorial treatment and the unresolved T2 matrix; do not imply they are covered by this draft.
- Add complete experimental environment details from provenance manifests (host OS/kernel, runtime/container versions, CPU/RAM, exact image digests and configuration hashes).
- Add the remaining project-wide results only where supported by audited artifacts.
- Prepare the abstract, introduction, related work, conclusion and artifact appendix after the claims and literature review are frozen.
- Have the academic supervisor review the research framing and institutional authorship/ethics requirements.



---

## Addendum — T0 cache-key partition differential (2026-12-16)

**Evidence source:** [Cross-tenant confirmatory rerun report](cross-tenant-confirmatory-rerun-2026-12-16.md). Workflow run [#49508256462, attempt 2](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49508256462), artifact ID `17031615163`, SHA-256 `727611e0885cd1e055e144d85c57e6d6a708cc9e4e74a1e7c1241f581e1e7f8d`. The rerun used source revision `21f7e44d4f3ca84978845303ec87729803805bb6`.

### A. Additional research question

**RQ5 — Tenant partitioning at T0:** Under the tested proxy adapter configurations, how does omitting versus explicitly including tenant context in the cache key affect the cross-tenant follower's response representation when no response `Vary` field supplies that partition?

This is a configuration-level T0 control and is distinct from the Phase 7 T1/T2 phase-controlled E10 experiments above.

### B. Design

Two 100-repetition mixed-tenant scenarios were executed per adapter:

1. **No-Vary condition:** the response does not declare tenant in `Vary`; the proxy adapter's configured key treatment determines whether tenant contexts are partitioned.
2. **Vary control:** the response declares `Vary: X-Remnant-Context-Tenant`.

Each trial contains a leader, same-tenant eligible follower and cross-tenant ineligible follower. The deterministic oracle evaluates recipient-specific body digests and application eligibility. The independent unit is the trial; the three recipient rows within a trial are not independent observations.

### C. Cross-tenant follower outcomes

| Adapter configuration | No-Vary: cross-tenant follower | Vary control: cross-tenant follower |
|---|---:|---:|
| Nginx 1.30.8, URI-only explicit cache key | 100/100 `unauthorized_reuse` | 100/100 `correct_partition` |
| Squid 7.2, default URI-based treatment | 100/100 `unauthorized_reuse` | 100/100 `correct_partition` |
| Squid 7.2, tenant-aware StoreID helper | 100/100 `correct_partition` | 100/100 `correct_partition` |
| Trickster 2.2.0 Basic, tenant in `cache_key_headers` | 100/100 `correct_partition` | 100/100 `correct_partition` |
| Trickster 2.2.0 Progressive, tenant in `cache_key_headers` | 100/100 `correct_partition` | 100/100 `correct_partition` |

Same-tenant followers were classified as `correct_reuse` in all no-Vary conditions. In Vary conditions, same-tenant followers were `correct_reuse` in 100/100 Trickster Basic, Trickster Progressive and Nginx trials, 99/100 Squid trials (one correct fallback), and 77/100 Squid StoreID trials (23 correct fallbacks). Leader rows were inconclusive under the current oracle and are not counted as follower outcomes.

For the Nginx and default Squid no-Vary conditions, the cross-tenant follower's body digest matched the leader tenant's expected representation rather than the follower's expected representation in all 100 repetitions per adapter. The oracle therefore classified all those rows as unauthorized reuse. This is an observed recipient-level representation and policy mismatch under the tested configurations.

### D. Configuration interpretation

The adapter configuration accounts for the differential:

- Nginx's explicit cache key is `"$scheme$proxy_host$request_uri"`; the tenant header is not in that key. The Vary control adds the tenant dimension through response metadata.
- Default Squid enables `collapsed_forwarding on` without the tenant-aware StoreID helper. The separate StoreID control uses `store_id_extras` and a helper that includes tenant in the storage key.
- Both Trickster modes explicitly include `X-Remnant-Context-Tenant` in `cache_key_headers`.

The results therefore support a cache-key partitioning interpretation. They do not show that a proxy engine universally enforces application authorization for every recipient. These are intentionally controlled adapter configurations, not statements about universal product defaults or every deployment.

### E. Claim boundaries and limitations

- The finding is scoped to the pinned images, explicit adapter configurations, scenarios and 100 repetitions per condition.
- Shared origin-request correlation is inferred evidence, not direct proof of internal follower registration/attachment.
- The result establishes externally observed wrong-tenant body delivery in the tested Nginx and default Squid no-Vary configurations; it does not identify the exact internal coalescing path.
- The Vary and tenant-key controls demonstrate that explicit tenant partitioning changes the recipient outcome in this lab.
- This T0 campaign does not replace or extend the T1/T2 phase-barrier sample counts. Keep it as a separate stratum in statistical summaries.
- Trickster Progressive's separate concurrent-header-map panic did not recur in this rerun. One successful rerun does not resolve that intermittent stability issue.

The campaign provides a direct configuration-level comparison for RQ5 and reinforces the study's central unit of correctness: the response received by each recipient, not merely the number of origin requests. Further independent reproduction and proxy-native instrumentation are required before making claims about internal attachment mechanisms.


---

## Addendum — Nginx tenant-keyed mitigation confirmation (2026-12-16)

**Evidence:** [Nginx tenant-keyed confirmatory report](nginx-tenant-keyed-confirmatory-2026-12-16.md). Workflow [#49866770050](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49866770050), job `153665952192`, artifact ID `17031808481`, artifact SHA-256 `5bdaafa6bc157e3fd190ec8431858277ae7901ce3bca2f4602bc48ce30cef12c`. Source revision `09872a3152566fe9fe3bd99208b1bc99ebe38c0f`. Nginx 1.30.8 immutable image digest: `sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3`.

### Treatment and result

The additive Nginx adapter differs from the baseline in its explicit cache key, which adds `$http_x_remnant_context_tenant`. In the 100-trial no-Vary condition, the cross-tenant follower was `correct_partition` in 100/100 trials, while the same-tenant follower was `correct_reuse` in 100/100. The Vary control produced the same outcomes: 100/100 correct cross-tenant partition and 100/100 same-tenant reuse. All 300 recipient rows in each condition were valid; no unauthorized-reuse, representation-mismatch, incomplete-response or timeout classifications occurred.

This is the mitigation counterpart to the baseline Nginx URI-only cache-key condition, whose no-Vary cross-tenant follower was classified as `unauthorized_reuse` in 100/100 trials. The baseline Vary control was correctly partitioned in 100/100 trials. Taken together, the configuration differential supports that adding the tenant dimension to the Nginx cache key eliminated the observed wrong-tenant response delivery in this controlled scenario.

The five-trial pilot matrix also completed: 13 scenarios, 155/155 valid recipient rows. The deliberately disallowed E07 scenario retained five unauthorized-reuse classifications. E08's omitted plan-key scenario retained five representation mismatches, demonstrating that tenant-aware keying does not automatically partition other response-affecting dimensions.

### Interpretation boundary

This is a configuration-specific mitigation result for Nginx 1.30.8 and a synthetic tenant context. It demonstrates recipient-level representation correctness for the tested tenant dimension, not universal application authorization or proof of the proxy's internal request-collapse attachment mechanism. Production partitioning must use trusted, canonical identity/context rather than a client-controlled header. Keep the Nginx baseline and tenant-keyed treatment as separate experimental conditions.


---

## Addendum — Nginx tenant-and-plan-keyed treatment (2026-12-16)

**Evidence:** [Nginx tenant-and-plan-keyed confirmatory report](nginx-tenant-plan-keyed-confirmatory-2026-12-16.md). Workflow [#49875052924](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49875052924), job `153695298367`, artifact ID `17037935956`, SHA-256 `76e6abd647c0fdb9d1afe66a3e42beca84d3744b9f58337ba4f7291b0e3e4e21`. Source revision `a781c80fb2ac1b5d993a59170b50403514d618f4`.

The tenant+plan treatment added both synthetic context dimensions to the Nginx cache key. Across 13 scenarios, all 155 recipient rows were complete. In E08, the premium-plan follower changed from five `representation_mismatch` classifications under URI-only and tenant-only keys to five `correct_fallback` classifications under the tenant+plan key; the same-plan follower remained `correct_reuse` in all five trials. The mixed-tenant control retained five correct partitions and five same-tenant correct-reuse classifications, with leader rows inconclusive.

This differential supports a bounded conclusion: tenant-only partitioning did not cover the plan-dependent representation in E08, while adding plan to the key prevented the observed mismatch by producing a safe fallback and retaining same-plan reuse. The separate plan-Vary control remained partly inconclusive. The matrix also retained five expected `unauthorized_reuse` rows in the deliberately ineligible E07 negative condition and 70 inconclusive rows overall; these are not treated as positive results.

The synthetic context headers are not a trusted identity mechanism. No claim is made that production deployments may safely accept client-supplied tenant or plan headers. Origin correlation remains insufficient to prove internal follower attachment. Results are limited to the pinned Nginx image, captured configuration, scenario definitions and repetitions.


## Phase 8 — trusted identity versus client-claimed context (validation pending)

Phase 8 introduces a synthetic credential-to-identity authority in the Go origin harness and an Nginx `auth_request` treatment. The runner sends a bearer credential independently of client-claimed tenant/principal/plan context. The authority resolves canonical identity; Nginx uses the returned tenant and plan in the cache key and overwrites representation-context headers before origin forwarding.

The first live pilot attempt failed before the protected origin request. The configured auth subrequest URI included `?$args`; the Nginx auth-request module uses its configured URI as the subrequest URI and does not parse the query suffix into a separate argument vector. This prevented the intended exact internal auth location from matching and produced an unexpected 404, surfaced as HTTP 500 to the runner. This was a harness routing defect, not a security result. The correction keeps the internal URI argument-free and passes the original request URI in a gateway-overwritten header. See the [Phase 8 root-cause and pilot status record](phase-8/trusted-identity-nginx-404-root-cause-and-pilot-status-2026-12-20.md).

The revised pilot now gates on 10 rows/5 followers, all rows valid, 5/5 correct follower partitions, tenant-A client claims separated from tenant-B authenticated identities, exact expected tenant-B body digests, 10 successful authentication-decision events, no Authorization forwarding to the protected origin, and a warmed-cache invalid-credential replay that must return 401 without a new origin request.

**Result status:** post-fix CI/pilot validation pending at manuscript revision time. No successful spoofing-resistance, production-authentication, or direct internal follower-attachment claim is made.
