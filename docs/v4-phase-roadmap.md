# REMNANT V4 / PRISM-Cache — 12-Phase Completion Roadmap

**Merged branch:** `main`  
**Audit branch:** `v4-final-audit`  
**Implementation/source audit:** `c948dbb6379c26f5f612659ef90ce1fa51967045` (historical implementation review snapshot).  
**Merged main head at audit start:** `984d11081438f0b182f1047046e62b100ce60584`.
**Latest full V4 CI:** [Workflow run 47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955) — all seven jobs passed on the latest candidate head, including the real-proxy matrix, clean-checkout reproduction, full V1/V2/V3/V4 regression, package/CLI smoke test, upstream Skipper regressions, and cumulative A–E evaluation.
**PR:** [#15](https://github.com/trilochan-prabakar/REMNANT/pull/15) merged on 7 December 2026; merge commit `984d11081438f0b182f1047046e62b100ce60584`. The post-merge V4 workflow trigger correction and audit fixes are under review on `v4-final-audit`.

| Phase | Workstream | Status | Completion evidence |
|---:|---|---|---|
| 1 | Controlled origin and event model | Complete | Event journal, controlled origin, deterministic checkpoints, correlated event tests |
| 2 | Authentication controller | Complete | Credential/helper state separation, transition validation, origin integration tests |
| 3 | Scheduler and synthetic coalescer orchestration | Complete | Cohort barriers, named phase scheduler, bounded runner and cancellation tests |
| 4 | Recipient oracle | Complete | SAFE/UNSAFE/INCONCLUSIVE per-recipient decisions and controlled unsafe/safe scenarios |
| 5 | Durable evidence and CLI | Complete | Transactional SQLite store, separate hash chains, verification/export/list/demo commands |
| 6 | Identity discovery and adapter contract | Complete | Differential probes, pairwise interactions, typed request/response contract and adapter capability boundaries |
| 7 | Squid 7.8 adapter | Complete | Five-trial loopback integration; all tested recipients origin-correlated; configuration/source validation |
| 8 | Skipper security regression | Complete with black-box limitation | Upstream vulnerable test reproduces on v0.28.36; same test passes on v0.28.37; official vulnerable black-box trials remain inconclusive |
| 9 | Trickster 2.2.0 adapter | Complete | Five-trial integration, non-cacheable controls, sequential reuse and same-principal controls |
| 10 | Interaction discovery and experimental orchestration | Complete | Pairwise 2×2 probes, auth transitions, phase scheduling, response policy/Vary/Set-Cookie/ETag controls and tests |
| 11 | Evaluation | Complete for the defined evaluation scope | 150/150 valid synthetic A–E trials; labeled-dataset metrics and evidence workflow |
| 12 | Release and publication package | Implementation merged; final audit and merged-commit validation in progress; public tag/release pending | Manuscript, public demo, evidence artifacts, reproduction scripts, release notes and package metadata prepared; audit findings and post-merge CI gate remain open |

## Phase definitions

### 1. Controlled Origin and Event Model
Build the synthetic origin, request/event correlation, controlled response gates, principal-specific canaries, and safe event metadata.

### 2. Authentication Controller
Model credential validity independently from authentication-helper state, including fresh, cached, delayed, failed, expired, and revoked conditions.

### 3. Scheduler and Synthetic Coalescer
Coordinate multi-participant arrivals at named checkpoints and provide controlled resource-only versus principal/resource flight behavior.

### 4. Recipient Oracle
Classify each recipient independently as SAFE, UNSAFE, or INCONCLUSIVE using authorization, response identity, canary, and header evidence.

### 5. Durable Evidence and CLI
Persist event and recipient-decision evidence transactionally, verify tamper-evident chains, and expose reproducible CLI workflows.

### 6. Identity Discovery and Adapter Contract
Probe selected request dimensions without persisting raw values, define typed adapters, and report only phases each adapter can reliably observe.

### 7. Squid 7.8 Adapter
Run the controlled private/no-store cross-principal experiment against pinned Squid 7.8 in an isolated integration environment.

### 8. Skipper Security Regression
Reproduce the upstream-known cross-user coalescing defect on v0.28.36 and validate the patched v0.28.37 regression. Keep official black-box results distinct from upstream source-level regression results.

### 9. Trickster 2.2.0 Adapter
Run equivalent controlled tests against the generic ObjectProxyCache path and include non-cacheable, sequential reuse, and same-principal controls.

### 10. Interaction Discovery and Experimental Orchestration
Combine pairwise identity interactions, authentication-state transitions, phase-aware scheduling, cache response directives, Vary, Set-Cookie, and conditional revalidation controls.

### 11. Evaluation
Provide explicit ground truth, repeated trials, invalid/inconclusive accounting, confidence intervals, cumulative ablation, labeled reference-dataset evaluation, and machine-readable evidence.

### 12. Release and Publication Package
Prepare user documentation, research manuscript, prior-art register, reproducibility instructions, evidence references, and release gates. The V4.0.0 release candidate includes the final manuscript, sanitized evidence, reproducibility scripts, and a public synthetic demonstration. The final release sequence is: complete and record the internal audits, pass the full V4 workflow on the final `main` candidate, create the `v4.0.0` tag on the approved commit, and publish the GitHub release. PR #15 is already merged. Independent second-operator reproduction and external cybersecurity/scholarly reviews are additional closeout requirements tracked in [the final closeout decision register](v4-final-closeout-decision.md); they remain pending until completed or explicitly deferred.

## Evidence and non-claims

- The A–E synthetic ablation is not a real-proxy benchmark. Conditions A–D redact oracle results and are not accuracy comparisons.
- The 30/30 E outcome is conditional on the controlled synthetic fault and shared environment.
- Squid and Trickster five-trial SAFE results are limited to the tested configuration and client-visible/origin-correlated evidence.
- The official Skipper v0.28.36 black-box run was INCONCLUSIVE; the upstream regression test is the successful known-vulnerability reproduction.
- The diagnostic and modified Skipper builds are not official release images; failed experiments remain documented as not demonstrated.
- No internal follower phase is inferred from elapsed time or origin request count alone.
- The roadmap marks implementation/evaluation work complete without claiming a public release or independently established research novelty.


## Post-merge closeout status

PR #16 merged as `c6d8e83c9290d593a379963f6560e75f550891f2`. The post-merge V4 workflow `47876712712` passed all nine jobs, including the real-proxy matrix. Nginx `47876713270` and Varnish `47876712876` also passed. The internal V4 audit and CI gates are complete; only the `v4.0.0` tag and public GitHub release remain. Independent external reviews and second-operator reproduction remain transparently deferred.
