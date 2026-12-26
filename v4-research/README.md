# REMNANT V4 Research — Research and Implementation

**Status (26 December 2026):** The REMNANT V4 research continuation is closed for experimentation and repository-side closeout. The Phase 21 evidence/claim audit passed; its artifact confirms 20 indexed experimental phases, 10 bounded claims, 180/180 Phase 20 trials, 540/540 recipient rows and zero broken README links. Phase 22 is the final repository-side closeout and adds no experiments. Its audit passed on commit `cd103800fde775155acfa8f3436ca0f9ccb5b9c4` (workflow [#51892252229](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51892252229)). The released V4.0.0 baseline is unchanged. PR #18 remains open, draft and unmerged. The PR head still uses the historical branch name `research/v5-phase-6-advanced-proxies`; the branch name is a repository metadata inconsistency, not a V5 project/release designation.

**Research candidate:** *Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing.*

## Architecture

The REMNANT V4 research implementation separates three responsibilities:

| Language | Component | Responsibility |
|---|---|---|
| Go | Controlled origin | Data/control listeners, synthetic identity authority, response and chunk gates, structured origin events |
| Rust | Experiment runner | Concurrent cohorts, T0/T1/T2 client-observable phase scheduling, response capture and runner event JSONL |
| Python | Analysis/oracle | Per-recipient protocol/application/representation evaluation, deterministic outcomes, evidence grades and reports |

The framework uses synthetic identities, credentials, tenants, plans and response canaries. It is a controlled research harness, not an unrestricted scanner, production proxy or authorization provider.

## Phase status

### Phase 1 — Research specification
Complete. Defines the research questions, reuse-eligibility model, outcome taxonomy, evidence grades, experiment matrix and reproducibility plan. See [research specification](research/phase-1/02-research-specification.md) and [reproducibility and paper plan](research/phase-1/06-reproducibility-and-paper.md).

### Phases 2–4 — Origin, runner and oracle
Engineering and CI validation complete.
- [Go controlled origin](origin-go/README.md)
- [Rust experiment runner](runner-rust/README.md)
- [Python analysis and deterministic oracle](analysis-python/README.md)

### Phase 5 — Initial proxy adapters
Integration exit complete for NGINX 1.30.8, Squid 7.2 (default and StoreID), and Trickster 2.2.0 (Basic and Progressive). The audited pilot contains 75 analysis reports and 3,775 valid recipient rows. The 39-cell general T1/T2 schedule artifact classified observational timeouts with zero counted trials; these are not correctness failures or capability passes. See [Phase 5 closeout](research/phase-5/phase-5-closeout-2026-12-10.md).

### Phase 6 — Advanced proxy integrations
Integration exit complete for Varnish Cache 9.1.0 and Apache Traffic Server 10.2.1. Both adapters passed route smoke and provenance capture. The audited campaign includes pilot matrices, 100-repetition T0 mixed-tenant/Vary controls and ATS open-read-retry controls. Varnish T2 was not validated in the original Phase 6 schedule; ATS T1/T2 followers used correct fallback paths in the tested configurations. See [Phase 6 closeout audit](research/phase-6/phase-6-closeout-audit-2026-12-10.md).

### Phase 7 — Per-recipient E10 cross-proxy evaluation
Bounded research closeout complete:
- Eight valid five-trial E10 cells across Varnish, ATS and Trickster Progressive: 40 valid trials and 120 recipient rows.
- Varnish T1 baseline/tenant-key confirmatory comparison: four cells × 100 trials. The deliberately unpartitioned test VCL produced unauthorized reuse in 100/100 mixed and 100/100 all-ineligible trials. The tenant-partitioned VCL produced 0/100 in each cohort while preserving same-tenant reuse.
- Trickster PCF AddClient registration was directly observed in a separate positive control. Registration is not proof of complete stream delivery.
- Varnish T2 remains intermittent and unresolved. NGINX and selected standard Trickster E10 schedules remain observationally unsupported in the relevant runs.

See [Phase 7 closeout and evidence audit](research/phase-7/phase-7-closeout-2026-12-10.md), [Varnish T2 diagnostic](research/phase-7/varnish-t2-diagnostic-2026-12-11.md), and [cross-tenant confirmatory rerun](research/phase-7/cross-tenant-confirmatory-rerun-2026-12-16.md).

### Phase 8 — Trusted identity versus client claims
Bounded five-repetition I03 trusted-identity NGINX pilot and invalid-credential warm-cache control completed and audited. This is a synthetic, configuration-specific identity experiment, not a production authentication assessment. See [Phase 8 evidence and root-cause report](research/phase-8/trusted-identity-nginx-404-root-cause-and-pilot-status-2026-12-20.md).

### Phase 9 — Differential trusted-identity matrix
Complete for the frozen synthetic NGINX protocol:
- Pilot I01–I06 completed and audited.
- Confirmatory I01–I04 and I06: 30 repetitions per cell, 60 recipient rows per cell; all expected follower outcomes observed.
- I05: 30 invalid-credential warm-cache sequences; all returned HTTP 401 after warm-up with zero protected-origin requests.
- I06: 30/30 wrong-representation outcomes in the deliberately unsafe claim-keyed negative control.

The raw confirmatory artifact was downloaded, hashed and independently inspected. These results do not establish direct internal NGINX follower attachment. See [Phase 9 plan](research/phase-9/phase-9-plan.md), [frozen confirmatory protocol](research/phase-9/phase-9-confirmatory-protocol-2026-12-20.md), and [confirmatory evidence audit](research/phase-9/phase-9-confirmatory-execution-and-evidence-audit-2026-12-20.md).

### Phase 10 — Research synthesis and publication preparation
Repository-side closeout complete. Deliverables:
- [Phase 10 plan](research/phase-10/phase-10-plan.md)
- [Full research manuscript draft](research/phase-10/remnant-v4-research-manuscript-2026-12-21.md)
- [Related-work and standards update](research/phase-10/phase-10-related-work-update-2026-12-21.md)
- [Evidence and reproduction index](research/phase-10/phase-10-evidence-and-reproduction-index-2026-12-21.md)
- [Final Phase 10 audit](research/phase-10/phase-10-final-audit-2026-12-21.md)
- [Machine-readable bibliography](research/phase-10/references.bib)
- [Pre-submission readiness checklist](research/phase-10/phase-10-pre-submission-readiness-checklist.md)

The manuscript is an internal-review draft, not a submitted or accepted paper. Independent external replication, final authorship/venue decisions and external review remain outside this repository closeout.

### Phase 11 — Varnish T2 follower-count and eligibility isolation
Additive extension opened after the original ten-phase roadmap closed. The existing five-attempt pilot isolates no-follower, same-tenant-only, cross-tenant-only and mixed-follower cohorts under the pinned Varnish 9.1.0 T2 fixture. Fourteen of 20 scheduled attempts produced valid reports; six incomplete attempts remain preserved. In valid follower rows, seven same-tenant followers were classified `correct_reuse` and six cross-tenant followers `unauthorized_reuse`. Attachment evidence is inferred (grade C), not direct Varnish waiter-registration proof.

- [Phase 11 plan and frozen confirmatory protocol](research/phase-11/phase-11-plan.md)
- [Phase 11 pilot execution and evidence audit](research/phase-11/phase-11-pilot-execution-and-evidence-audit-2026-12-21.md)
- [Phase 11 confirmatory evidence summarizer](research/phase-11/summarize_confirmatory.py)
- [Phase 11 confirmatory execution and evidence audit](research/phase-11/phase-11-confirmatory-execution-and-evidence-audit-2026-12-21.md)
- [Phase 11 confirmatory workflow](../.github/workflows/remnant-v4-research-phase11-varnish-t2-confirmatory.yml)

The 30-attempt-per-cell campaign is complete and audited: 61 valid trial reports and 59 incomplete attempts across 120 scheduled attempts. Completed reports consistently show correct same-tenant reuse and cross-tenant unauthorized reuse in the tested unpartitioned VCL; the leader first-chunk barrier timed out in every incomplete attempt, including the no-follower control. See the [confirmatory execution and evidence audit](research/phase-11/phase-11-confirmatory-execution-and-evidence-audit-2026-12-21.md).

### Phase 12 — Leader first-chunk barrier isolation
First 120-attempt no-follower diagnostic campaign completed and audited. Valid reports: 8 KiB 22/30, 16 KiB 20/30, 24 KiB 27/30, 32 KiB 30/30; all 21 incomplete attempts observed the first client-visible chunk only after the five-second barrier timeout. The workflow ran sizes in fixed 8→16→24→32 KiB order in every block, confounding size with execution position and possible warm-up effects. Results are descriptive only; balanced-order replication is required before attributing differences to chunk size. See the [Phase 12 plan](research/phase-12/phase-12-plan.md) and [execution and evidence audit](research/phase-12/phase-12-execution-and-evidence-audit-2026-12-21.md).

### Phase 13 — Balanced-order Varnish T2 replication
A 120-attempt no-follower replication completed with a four-position Latin-square rotation. Position balance was verified with zero order-integrity errors. Valid reports: 8 KiB 21/30, 16 KiB 23/30, 24 KiB 29/30, 32 KiB 30/30; 17 attempts were incomplete. The outcome gradient persists after balancing execution position, supporting a bounded association in the pinned fixture—not a universal threshold or proven internal Varnish mechanism. See the [Phase 13 plan](research/phase-13/phase-13-plan.md) and [execution and evidence audit](research/phase-13/phase-13-execution-and-evidence-audit-2026-12-21.md).

### Phase 14 — Synchronized Varnish T2 TCP delivery trace — complete
The successful corrective campaign [run #25](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51088385451) completed all 120 balanced-order attempts; all ten workflow steps passed. The inspected artifact (ID 17561345592; ZIP SHA-256 83b73573fecd21d3ec5b21e45e48066ab97c362a84e8d4e7811e6f1bc409e78b) contains 11,518 packet metadata rows, 30 attempt directories, zero reconciliation integrity errors and no retained PCAP. tcpdump reported zero kernel drops. Backend and client TCP payload observations were present in both directions for 29/30 8 KiB attempts and 30/30 attempts at each of 16, 24 and 32 KiB. Valid runner reports: 8 KiB 26/30, 16 KiB 23/30, 24 KiB 26/30, 32 KiB 30/30. These are fixture-bounded packet observations, not proof of Varnish internal buffering/waiter state or a product defect. Earlier extraction failures remain preserved in the audit history.

- [Phase 14 execution and evidence audit](research/phase-14/phase-14-execution-and-evidence-audit-2026-12-22.md)
- [Phase 14 plan](research/phase-14/phase-14-plan.md)
- [Phase 14 TCP trace reconciler](research/phase-14/summarize_tcp_trace.py)
- [Phase 14 workflow](../.github/workflows/remnant-v4-research-phase14-varnish-t2-tcp-trace.yml)

### Phase 15 — PR-triggered rerun and cross-run evidence reconciliation — complete

All 18 workflows triggered by the latest PR commit completed successfully. The four Varnish T2 campaigns scheduled 480 attempts in total and produced 355 valid reports and 125 incomplete attempts; these are distinct experiments and must not be pooled as independent observations. Latest valid reports: Phase 11 86/120, Phase 12 82/120, Phase 13 106/120, Phase 14 81/120. The latest run-to-run differences are material and are retained rather than replacing earlier executions.

The latest Phase 14 TCP artifact contains 11,923 packet metadata rows, zero reconciliation integrity errors, measured UTC alignment for 120 attempts, and nonzero TCP segment-payload observations on the monitored backend and client-facing tuples in all 120 attempts. These are not decoded HTTP body observations. Runner-level barrier outcomes still include 39 incomplete attempts. Packet presence does not prove application consumption or Varnish internal buffering/waiter state.

The separate Trickster instrumentation run directly recorded ten follower registrations across five T2 trials, all before origin gate release. Registration is direct call-site evidence, not proof of complete stream delivery. Instrumented/uninstrumented functional outcomes matched in this small comparison; latency deltas are descriptive only.

See the [Phase 15 cross-run stability and evidence reconciliation audit](research/phase-15/phase-15-cross-run-stability-and-evidence-reconciliation-2026-12-22.md) for run IDs, artifact digests, per-cell outcomes and interpretation limits. The next research priority is per-attempt reconciliation of runner, origin and TCP timelines, followed by a claim-driven audit of unsupported E01–E10 × proxy × phase cells.

### Phase 16 — Per-attempt runner/TCP chronology audit — complete

A new offline reconciler was tested against both the earlier successful Phase 14 run #25 and the latest PR-triggered Phase 14 artifact. In the latest run, 39 attempts missed the five-second T2 barrier; all 39 had nonzero TCP segment-payload observations on the published port 8084 tuple. In 35/39, the runner recorded `response_chunk_observed` only 1.186–1.686 ms after `schedule_observation_failed`; none emitted `leader_first_chunk_observed`. The earlier run showed the same event-order pattern in 13/15 timeouts.

This narrows the observation to late body-stream reads relative to the runner's five-second deadline. TCP metadata does not decode HTTP body bytes, and the capture host clock is not independently calibrated to process clocks; no internal Varnish mechanism is inferred. See the [Phase 16 per-attempt chronology audit](research/phase-16/phase-16-per-attempt-runner-tcp-chronology-audit-2026-12-22.md) and [reconciliation script](research/phase-16/reconcile_tcp_attempts.py).

### Phase 17 — T2 observation-timeout sensitivity — execution audited

Two workflow executions on the same frozen commit completed successfully: [push run #51120028410](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51120028410) and [pull-request run #51120042607](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51120042607). Each executed the full 160-attempt, 16-cell, ten-block matrix. Both artifacts were downloaded and independently inspected; each contains all attempt rows and manifests, with zero summarizer integrity errors.

The bounded finding is chunk-size-dependent. For 8 KiB, valid reports rose with the observation deadline in both runs (push: 2/10, 2/10, 5/10, 6/10; PR: 0/10, 2/10, 5/10, 6/10). The 32 KiB condition completed 10/10 at every deadline in both runs. The 16 and 24 KiB conditions were non-monotonic, so the results do not establish a universal longer-timeout benefit.

All 320 attempts observed leader headers and an origin first-chunk write/flush event. The 117 incomplete attempts were specifically first-body-chunk observation timeouts. In 112 of those, the runner recorded `response_chunk_observed` about 1–2 ms after its timeout event; five had no client response-chunk event before cleanup. These observations implicate the client-observation boundary in this fixture but do not establish packet delivery timing or an internal Varnish mechanism. The two runs share a commit and deterministic block schedule; they are reported separately, not pooled as independent trials.

- [Phase 17 design and reproduction plan](research/phase-17/phase-17-design-and-reproduction-plan-2026-12-22.md)
- [Phase 17 execution and evidence audit](research/phase-17/phase-17-execution-and-evidence-audit-2026-12-22.md)
- [Hash-pinned timeout matrix generator](research/phase-17/generate_timeout_matrix.py)
- [Attempt-level timeout summarizer](research/phase-17/summarize_timeout_matrix.py)
- [Phase 17 GitHub Actions workflow](../.github/workflows/remnant-v4-research-phase17-t2-timeout-sensitivity.yml)

The execution audit records both artifact IDs, SHA-256 digests, per-cell results and interpretation limits. The result is diagnostic, not a production timeout recommendation.

### Phase 18 — Direct-origin versus Varnish first-chunk route control — complete

Phase 18 is complete. Three 240-attempt executions compared four no-follower T2 first-chunk sizes (8/16/24/32 KiB) across direct-origin and pinned Varnish 9.1.0 routes. Direct-origin passed 120/120 in every execution. Varnish passed 73/120 in the first execution, 103/120 in the push repeat and 77/120 in the pull-request repeat. The 32 KiB Varnish condition passed 30/30 in all three; smaller-size outcomes varied, particularly at 16 KiB.

Both repeat artifacts were downloaded and independently reconciled: 240 attempt rows each, complete 30 × 8 block matrices, balanced execution positions, all route/provenance/run/schedule manifests parsed, all runner and origin event files present, pinned Varnish image identity consistent, and zero integrity errors. Incomplete attempts remain in their scheduled denominators and were all T2 first-client-body-chunk observation timeouts.

The two repeat workflows used the same seed (20261224) and identical generated schedule hash. They are separate executions of the same seeded order, not independent randomized schedules; they are reported separately and not pooled. The original execution used seed 20261223.

The corrected timing analysis uses response-header and first-body-chunk events from the same runner request task. The earlier coordinator wait-entry-based latency calculation was rejected. The result is a bounded observation of the Varnish-path/topology interaction in this pinned fixture; it does not identify an internal Varnish mechanism, establish a product defect or support a production timeout recommendation.

- [Phase 18 design and reproduction plan](research/phase-18/phase-18-design-and-reproduction-plan-2026-12-22.md)
- [Phase 18 execution and evidence audit](research/phase-18/phase-18-execution-and-evidence-audit-2026-12-22.md)
- [Hash-pinned route matrix generator](research/phase-18/generate_route_matrix.py)
- [Corrected attempt-level route reconciler](research/phase-18/summarize_route_matrix.py)
- [Phase 18 GitHub Actions workflow](../.github/workflows/remnant-v4-research-phase18-route-control.yml)
- [Direct-origin Compose port override](adapters/varnish/compose.phase18-direct-origin.yaml)

### Phase 19 — Heterogeneous Trickster PCF registration confirmation — complete

Phase 19 joined native `ProgressiveCollapseForwarder.AddClient` call-site observations to the existing heterogeneous E10 T2 recipient oracle. Workflow [run #51153462064](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51153462064) completed successfully with every workflow step passing. Its artifact (ID `17588795338`; ZIP SHA-256 `867c663e96572791b09a711401bbb90caa4b7e6794149fdbe40a3182bd348677`) was downloaded and independently inspected.

- Mixed cohort: 5/5 instrumented trials and 5/5 uninstrumented trials valid; 15 recipient rows per arm. Same-tenant eligible follower: 5/5 `correct_reuse` and registered with the leader's flight in all five instrumented trials. Cross-tenant ineligible follower: 5/5 `correct_partition` and never registered with the leader's flight.
- All-ineligible cohort: 5/5 trials valid in each arm; 15 recipient rows per arm. Both cross-tenant followers were `correct_partition` in all ten instrumented follower observations and never registered with the leader's flight.
- Across both cohorts, the verifier recorded 20 direct follower-request AddClient events (10 per cohort) and 30 total `pcf_client_registered` events including leader registrations. Every recorded registration preceded the origin's later-chunk gate release.
- Instrumented/uninstrumented comparisons were equivalent across all 30 recipient rows for outcome, completion, HTTP status, body SHA-256 and body byte count. The sequential five-trial arms provide descriptive functional equivalence, not a randomized performance or zero-overhead result.
- Pinned Trickster source: v2.2.0, commit `7788e6dbacb461b8da009ed3d403286024c9a4cc`. The instrumented local image digest is `sha256:635bad3e56ad921f53506fcc6bc3f5e4d468098443bc4d6fc5cda860e6a32c1f`; the uninstrumented upstream image digest is `sha256:5ff59f5167e5ca1240d75f8c1973af277b1d950cdad415bffe271ce5947c4746`. Effective progressive config and both scenario hashes are recorded in the artifact provenance manifests.

The result establishes direct registration at the instrumented call site and same-flight correlation only for these captured runs. AddClient registration is not proof of complete stream delivery, and the experiment does not establish behavior for other Trickster versions, configurations, proxies or phases. Earlier failed validation attempts and their verifier-path defects remain part of the workflow history; only the final audited run is counted as the Phase 19 execution.

- [Phase 19 protocol](research/phase-19/phase-19-heterogeneous-trickster-pcf-registration-plan-2026-12-23.md)
- [Phase 19 execution and evidence audit](research/phase-19/phase-19-execution-and-evidence-audit-2026-12-23.md)
- [Phase 19 workflow](../.github/workflows/remnant-v4-research-phase19-heterogeneous-pcf.yml)

### Phase 20 — Cross-proxy confirmatory validation — complete

Workflow [run #51348132604](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51348132604) passed all steps. The downloaded artifact (ID `17668038810`; ZIP SHA-256 `5a9ffdedb4227c5c826b771c7c03569508f6747dfb981096dd2514a443777802`) was independently inspected. Six frozen cells completed 30/30 trials each: 180/180 valid trials and 540/540 valid recipient rows.

| Proxy | Cohort | Phase | Observed follower outcomes | Trials |
|---|---|---|---|---:|
| ATS 10.2.1 | Mixed | T1 | 30 same-tenant correct_fallback; 30 cross-tenant correct_partition | 30/30 |
| ATS 10.2.1 | All-ineligible | T1 | 60 cross-tenant correct_partition | 30/30 |
| ATS 10.2.1 | Mixed | T2 | 30 same-tenant correct_fallback; 30 cross-tenant correct_partition | 30/30 |
| ATS 10.2.1 | All-ineligible | T2 | 60 cross-tenant correct_partition | 30/30 |
| Trickster Progressive 2.2.0 | Mixed | T2 | 30 same-tenant correct_reuse; 30 cross-tenant correct_partition | 30/30 |
| Trickster Progressive 2.2.0 | All-ineligible | T2 | 60 cross-tenant correct_partition | 30/30 |

All 540 rows were complete HTTP 200 responses with non-empty bodies and scenario-expected SHA-256 digests. There were zero invalid rows, timeouts, incomplete responses, representation mismatches or unauthorized-reuse outcomes. Every cell retained 30 runner and 30 origin JSONL files, with experiment IDs correlated within each pair.

The key difference is proxy-specific: ATS same-tenant followers used the correct fallback path at T1/T2; Trickster Progressive same-tenant followers reused the leader representation at T2. All ineligible cross-tenant followers partitioned correctly. These are recipient outcomes, not proof of identical internal mechanisms. ATS's captured native cache log was empty, so no direct ATS attachment evidence is claimed. Trickster Phase 20 used the uninstrumented upstream image; its separate Phase 19 AddClient evidence remains a five-trial instrumented result and is not proof of complete delivery.

Each cell's trial-level composite outcome was correct in 30/30 trials; the descriptive 95% Wilson interval is approximately 88.6%–100% under a binomial model. Follower rows within a trial are correlated and are not independent observations. Do not pool proxy/phase strata or generalize to production.

- [Phase 20 protocol](research/phase-20/phase-20-cross-proxy-confirmatory-plan-2026-12-23.md)
- [Phase 20 execution and evidence audit](research/phase-20/phase-20-execution-and-evidence-audit-2026-12-23.md)
- [Machine-readable Phase 20 summary](research/phase-20/phase20-results-summary.json)
- [Phase 20 workflow](../.github/workflows/remnant-v4-research-phase20-cross-proxy-confirmatory.yml)

Earlier Phase 20 validation failures occurred before proxy experiments and are not counted. The final successful workflow and audited artifact above are the sole confirmatory execution reported here.

## Research interpretation and limitations

- Request collapsing, streaming miss, cache-key partitioning and tenant isolation are established prior art.
- Results apply to exact synthetic scenarios, pinned builds and adapter configurations; they are not universal proxy vulnerability or safety claims.
- T0/T1/T2 are client-observable barriers, not universal internal proxy states.
- Origin request counts, shared IDs, cache HITs and response similarity do not prove internal follower attachment.
- Only the separate Trickster PCF instrumentation directly records AddClient registration at its call site; it does not prove complete stream delivery.
- The NGINX trusted-identity track is separate from the cross-proxy E10 study.
- Invalid, incomplete, timeout and unsupported cells remain documented; the full E01–E10 × proxy × phase matrix is not complete.

## Pull request and release state

The additive REMNANT V4 research continuation is tracked on [PR #18](https://github.com/trilochan-prabakar/REMNANT/pull/18), which must remain **open, draft and unmerged** unless explicit merge authorization is provided. The separate V4.0.0 baseline is already released; this research continuation does not create or authorize another release or tag. The current PR head branch retains the legacy name `research/v5-phase-6-advanced-proxies`; no branch rename has been performed.


### Phase 21 — Final evidence and claim audit

Phase 21 is a repository-side evidence/claim audit, not a new experimental campaign. Its successful workflow run [#51352751842](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51352751842) on commit `e679c20334e0706578f82efdf4e18cf7fb8c8c0a` produced an audit artifact confirming 20 indexed experimental phases, 10 bounded claims, the Phase 20 totals of 180 valid trials and 540 valid recipient rows, and zero broken internal README links in the audited set. The evidence index remains limited to the twenty numbered experimental phases; Phase 21 audits evidence and claims rather than adding another experiment.

### Phase 22 — Final research and repository closeout

Phase 22 is the final closeout of this REMNANT V4 research continuation. It reconciles the manuscript status, claim ledger, evidence index, readiness checklist and repository status without adding another proxy experiment or changing the released V4.0.0 baseline.

- [Phase 22 final closeout and disposition](research/phase-22/phase-22-final-closeout-2026-12-26.md)
- [Phase 22 closeout audit](research/phase-22/audit_closeout.py)
- [Phase 22 closeout workflow](../.github/workflows/remnant-v4-research-phase22-final-closeout.yml)

The repository-side audit checks manuscript status, V4 naming, the Phase 1–20 experimental evidence index, the ten bounded claims, internal documentation links and the explicit research boundary. Human authorship, independent review, venue selection, external reproduction and submission authorization remain outstanding and cannot be certified by CI. No Phase 23 is planned. PR #18 remains open, draft and unmerged.

**Final disposition:** repository-side closeout is complete; scholarly/publication readiness is not certified. Do not infer that green CI means independent validation, paper acceptance or submission approval.
