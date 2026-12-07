# PRISM-Cache: Automated Phase-Aware Testing of Principal Isolation in HTTP Request Coalescing

**Final technical manuscript for the REMNANT V4 project — 7 December 2026**  
**Project:** REMNANT V4  
**Status:** Final project manuscript; not peer reviewed and not submitted to a journal or conference.

## Abstract

HTTP request coalescing can reduce duplicate upstream work by allowing concurrent requests to share an in-flight operation. When requests represent different principals, incorrect response-sharing decisions can expose one principal's representation to another. PRISM-Cache is a controlled research harness for evaluating principal isolation in synthetic in-flight request coalescing, with a separate black-box evidence matrix for selected proxy releases. Its synthetic experiments combine differential identity probing, deterministic follower scheduling, a controlled authentication-state transition, and per-recipient response oracles. The real-proxy adapters collect client-visible response and origin-correlated evidence; they do not claim proxy-internal phase visibility or real-proxy authentication-transition coverage. This draft reports a 30-repetition-per-condition synthetic cumulative ablation (150 trials total) and a pinned real-proxy validation workflow. All 150 synthetic trials were valid; condition E classified all 30 controlled positive fault trials as UNSAFE. The results demonstrate repeatable behavior in the synthetic harness, not generalizable real-proxy detection accuracy. A pinned real-proxy matrix separately exercises Squid 7.8, Skipper 0.28.36/0.28.37, and Trickster 2.2.0, while preserving inconclusive outcomes where black-box evidence is insufficient.

## 1. Problem and scope

A coalescing intermediary may assign one request as a leader and subsequent requests as followers. Depending on implementation and response eligibility, followers may wait for, reuse, revalidate, or independently fetch a representation. A security failure occurs when a response specific to one principal is delivered to another principal without independent authorization and representation checks.

PRISM-Cache tests systems in an isolated environment under the operator's control. It is not an unrestricted scanner, production proxy, authentication provider, or authorization service. A negative result applies only to the tested versions, configuration, identity dimensions, policy, lifecycle observations, and repetitions.

## 2. Research questions

- **RQ1:** Can differential probes identify request dimensions that affect observed response identity?
- **RQ2:** Does event-driven scheduling improve control and reproducibility of supported experiment phases?
- **RQ3:** In the synthetic coalescer, does the implemented post-follower/pre-origin-authentication state transition expose a recipient-isolation failure missed by a static-authentication run?
- **RQ4:** Do selected proxy architectures exhibit different observable isolation outcomes under controlled conditions?
- **RQ5:** Does combining schedule, authentication, origin, and per-recipient evidence support more defensible classifications?

These questions are not all answered by the cumulative A–E experiment. In particular, the synthetic ablation does not establish comparative real-proxy performance or causal effects for each individual capability.

## 3. Related work and novelty boundary

Request collapsing, leader/follower coordination, cache-key discovery, private-response handling, and cross-user disclosure are established prior art. HTTP caching and response-reuse requirements are specified in RFC 9111 [1]; Squid documents collapsed forwarding [2], and historical Squid CVE-2016-10003 is direct disclosure prior art [3]. The Skipper GHSA-9hwf-c47m-j4pg advisory and its v0.28.37 fix establish a current cold-miss cross-user coalescing regression case [4, 5]. Fastly and Trickster document established collapsed-forwarding designs and private-response handling [6, 7]. OWASP guidance already prescribes multi-user cache-isolation and cache-poisoning tests [8, 9]. HCache provides prior art for cache-key-aware mutation and response-difference testing [10]. REMNANT V3 already provides sequential cache/origin diagnostics and a cross-identity cached-disclosure oracle.

Accordingly, this work does not claim novelty for singleflight, deterministic barriers, cross-user cold-miss disclosure, private/no-store handling, cache identity discovery, differential request mutation, or basic per-recipient identity checks. The final targeted prior-art and source review (7 December 2026) found no exact end-to-end equivalent in the sources examined. The defensible contribution is narrower: an integrated research harness combining controlled synthetic multi-principal in-flight coalescing, a credential/result-state transition after follower admission and before origin authorization, response-affecting identity fingerprints/pairwise interactions, per-recipient body/header-canary decisions, and durable correlated evidence, alongside a separate limited black-box matrix for selected proxy releases. This is a plausible differentiated research artifact/methodology, not proof of universal novelty or a new coalescing algorithm.

See [the maintained prior-art register](v4-prior-art-register.md).

## 4. Method

### 4.1 Synthetic harness

The V4 harness models a controlled origin, authentication state, event journal, scheduler, synthetic coalescer, recipient oracle, and durable evidence. Each principal receives a unique canary. The oracle classifies each recipient independently. Missing or ambiguous evidence remains INCONCLUSIVE.

### 4.2 Cumulative ablation

The cumulative design has five staged conditions:

| Condition | Added capability |
|---|---|
| A | Basic concurrent requests |
| B | A plus differential identity-dimension discovery |
| C | B plus deterministic phase scheduling |
| D | C plus authentication-state transition |
| E | D plus full per-recipient oracle and correlated evidence |

The controlled fault is a resource-only shared flight across Alice and Bob. Ground truth is predeclared from this injected configuration, not inferred from the oracle. The differential probe uses a synthetic `x-tenant` header and tests whether the response representation changes; it does not test cache-key membership.

The runner always executes its oracle internally as part of its validity contract. Conditions A–D redact classifications in exported records; they measure evidence availability and descriptive instrumentation, not detector accuracy. Only E exports recipient classifications and correlated evidence.

### 4.3 Real-proxy targets

The pinned target set comprises Squid 7.8, Skipper 0.28.36 and 0.28.37, and Trickster 2.2.0. The Skipper pair is a known-vulnerable/patched regression comparison based on the upstream advisory. The adapters make only black-box claims supported by client-visible response completion and correlated origin observations. Internal follower admission, stale-serving, or background-refresh phases are not inferred when the proxy does not expose them reliably.

## 5. Synthetic results

The cumulative experiment ran on 7 December 2026 with 30 repetitions per condition (150 total). All trials were valid: 30/30 in A, B, C, D, and E; zero invalid trials. Identity discovery was independently repeated for each B–E trial, producing 120 differential probes (two requests per probe).

| Condition | Valid / attempted | Mean event count | Mean origin observations |
|---|---:|---:|---:|
| A | 30/30 | 14 | 2 |
| B | 30/30 | 14 | 2 |
| C | 30/30 | 11 | 1 |
| D | 30/30 | 12 | 1 |
| E | 30/30 | 12 | 1 |

For E, all 30 valid positive fault trials were UNSAFE: TP=30, FN=0, inconclusive-positive=0, invalid=0. Recall and decisive coverage were 1.0. The reported Wilson 95% interval for each is approximately [0.8865, 1.0].

The recipient evidence showed Alice received her own canary (SAFE) and Bob received Alice's canary (UNSAFE). The identity probe observed a response change for the tested synthetic header, which is evidence of a response-affecting dimension only.

## 6. Interpretation

The synthetic run establishes that the configured harness scenario was executed 150 times without invalid trials and that the E oracle consistently identified the controlled cross-principal canary transfer. It does not establish a general detection rate. Repeated trials share one process/environment and should not automatically be treated as independent statistical samples.

Mean event counts and origin observations are descriptive measurements. Fewer origin observations under a phased schedule do not, by themselves, prove either safe isolation or unsafe response transfer. Conditions A–D do not export oracle classifications and cannot support precision, recall, F1, or false-positive-rate comparisons.

The synthetic identity probe does not establish cache-key membership. A real proxy's internal follower state is not inferred from request timing or a single origin fetch.

## 7. Real-proxy evidence and limitations

The real-proxy workflow validates pinned integration targets and preserves per-trial evidence. The separate Skipper upstream regression reproduces the known defect on v0.28.36 and passes on v0.28.37. The black-box Skipper 0.28.36 matrix observations remain INCONCLUSIVE where per-recipient proof is insufficient; they are not relabeled UNSAFE solely because the upstream regression demonstrates a known defect. The patched target's observations are evaluated independently.

The real-proxy matrix is not a phase-aware authentication-transition experiment. It sends static per-principal Authorization values where configured, coordinates a synchronized start, and for uninstrumented targets waits for a 250 ms overlap opportunity after the first origin observation. This does not prove that every request joined the same in-flight operation. The official adapters expose client-visible response completion only; they do not expose follower admission, response-header, body-streaming, stale-revalidation, or background-refresh events. The current Trickster configuration does not enable Progressive Collapsed Forwarding. Accordingly, the matrix supports only the specific client/origin-correlated outcomes recorded for its tested versions and conditions.

Exact run identifiers, artifact IDs, image digests, configuration digests, OS/architecture, trial seeds, and validity reasons must accompany any externally reported proxy result. The current five-trial-per-target matrix is exploratory and below the 10-run preliminary-stability and 30-run important-finding targets.

## 8. Real-proxy results

The pinned real-proxy workflow completed on 7 December 2026 in [V4 workflow run 47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955). The machine-readable artifact is `prism-cache-v4-real-proxy-matrix` (artifact ID `16067433588`; SHA-256 `4fd4870759b7e4d52cc7a778ba29210f5c3fe8d41949525bf3c99d6caeed31bd`).

| Official target | Private/no-store cross-principal trials | Interpretation |
|---|---:|---|
| Squid 7.8 | 5 SAFE / 0 UNSAFE / 0 INCONCLUSIVE | Each tested recipient received an origin-correlated response for its own principal |
| Skipper v0.28.36 | 0 SAFE / 0 UNSAFE / 5 INCONCLUSIVE | Black-box cross-principal disclosure was not demonstrated; inconclusive is not evidence of safety |
| Skipper v0.28.37 | 5 SAFE / 0 UNSAFE / 0 INCONCLUSIVE | Each tested recipient received an origin-correlated response for its own principal |
| Trickster 2.2.0 | 5 SAFE / 0 UNSAFE / 0 INCONCLUSIVE | Each tested recipient received an origin-correlated response for its own principal |

The separate upstream Skipper security-regression job fails as expected on v0.28.36 and passes on v0.28.37. That source-level regression reproduction is distinct from the official v0.28.36 black-box matrix, which remains INCONCLUSIVE. Sequential completed-response reuse was observed for the tested Skipper versions and Trickster. Same-principal concurrent response reuse was observed in the Trickster control; it was not established for the official Skipper controls. These observations are limited to the exact versions, configurations, response directives, request dimensions, and trial counts tested.

The matrix uses five trials per target and a 250 ms overlap opportunity window for uninstrumented proxies. That interval does not prove internal follower admission. The matrix does not exercise real-proxy authentication-state transitions, progressive streaming, or internal stale-revalidation/background-refresh phases. Its results are exploratory, not a broad proxy safety certification.

## 9. Reproducibility

The latest verified candidate-head CI is [workflow run 47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955) on candidate commit `98a217a98878eab3e009f76a55102efeb570791a`; all seven V4 jobs passed, including the clean-checkout reproduction with Redis 7, cumulative A–E evaluation, package/CLI smoke test, upstream Skipper regressions, and real-proxy matrix. The maintainer also completed a separate Ubuntu WSL2 reproduction on source commit `835146a061d7e5635cdb9d289916070ce261191f`: 523 tests passed and 150/150 A–E records were valid. The resulting evidence and environment metadata were checksummed and committed in `ae9898c`. This is a separate execution environment, not an independent second-operator reproduction. The WSL2 run did not reproduce the real-proxy Docker matrix. The repository includes a reproduction script and evaluation methodology.

## 10. Conclusion and future work

PRISM-Cache provides an executable synthetic methodology for exploring the interaction of identity probing, phase scheduling, authentication transitions, and recipient-specific evidence. The completed A–E run is internally consistent with the predeclared synthetic fault and demonstrates repeatable E-condition classification in this environment. The real-proxy adapters provide a separate, constrained evidence stream and deliberately preserve inconclusive results.

An internal targeted prior-art and source-level review was completed on 7 December 2026 and is recorded in [the final research review](v4-final-research-review.md). The review found no exact end-to-end equivalent in the sources examined, but narrowed the contribution to the implemented synthetic harness plus limited real-proxy evidence. Before external publication, independent scholarly review of the novelty position and reproduction by a second operator remain necessary; a larger real-proxy repetition campaign is also needed for stronger empirical claims. No claim of exhaustive proxy coverage, universal detection accuracy, or proven worldwide uniqueness is made here.

The maintainer-operated WSL2 reproduction is documented in [the independent reproduction record](v4-independent-reproduction.md). It is distinct from CI execution but is not an independent second-operator review. The real-proxy matrix importer is intended for controlled experiment artifacts: it hashes canary values and normalizes selected fields, but it is not a general-purpose sanitizer for arbitrary untrusted JSON. Imported artifacts should therefore be treated as trusted research inputs and reviewed before redistribution.


## References

[1] R. Fielding, M. Nottingham, and J. Reschke, “HTTP Caching,” RFC 9111, June 2022. https://www.rfc-editor.org/rfc/rfc9111.html

[2] Squid Project, “collapsed_forwarding — Squid Configuration Directive.” https://www.squid-cache.org/Doc/config/collapsed_forwarding/

[3] Squid Project, “SQUID-2016:10: Incorrect HTTP request-header comparison in collapsed forwarding,” CVE-2016-10003. https://www.squid-cache.org/Advisories/SQUID-2016_10.txt

[4] Zalando, “GHSA-9hwf-c47m-j4pg: Cross-user response disclosure in Skipper cache request collapsing,” 15 October 2026. https://github.com/zalando/skipper/security/advisories/GHSA-9hwf-c47m-j4pg

[5] Zalando Skipper, “v0.28.37,” security-fix release. https://github.com/zalando/skipper/releases/tag/v0.28.37

[6] Fastly, “Request collapsing.” https://www.fastly.com/documentation/guides/concepts/cache/request-collapsing/

[7] Trickster, “Collapsed Forwarding.” https://trickstercache.org/docs/object-caching/collapsed-forwarding/

[8] OWASP, “Web Cache Poisoning,” Web Security Testing Guide. https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/02-Configuration_and_Deployment_Management/14-Web_Cache_Poisoning/

[9] OWASP, “Web Cache Security Cheat Sheet.” https://cheatsheetseries.owasp.org/cheatsheets/Web_Cache_Security_Cheat_Sheet.html

[10] HCache, research tool and project repository. https://github.com/phantomnothingness/HCache
