# REMNANT V5 — Research and Implementation

**Status:** The Phase 16 documentation revision passed all 18 PR workflows. Phase 17's 160-attempt timeout-sensitivity campaign is now queued/running on the current branch head; its results are pending. PR #18 remains open, draft and unmerged.

**Research candidate:** *Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing.*

## Architecture

V5 separates three responsibilities:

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
- [Full research manuscript draft](research/phase-10/remnant-v5-research-manuscript-2026-12-21.md)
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
- [Phase 11 confirmatory workflow](../.github/workflows/v5-phase11-varnish-t2-confirmatory.yml)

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
- [Phase 14 workflow](../.github/workflows/v5-phase14-varnish-t2-tcp-trace.yml)

### Phase 15 — PR-triggered rerun and cross-run evidence reconciliation — complete

All 18 workflows triggered by the latest PR commit completed successfully. The four Varnish T2 campaigns scheduled 480 attempts in total and produced 355 valid reports and 125 incomplete attempts; these are distinct experiments and must not be pooled as independent observations. Latest valid reports: Phase 11 86/120, Phase 12 82/120, Phase 13 106/120, Phase 14 81/120. The latest run-to-run differences are material and are retained rather than replacing earlier executions.

The latest Phase 14 TCP artifact contains 11,923 packet metadata rows, zero reconciliation integrity errors, measured UTC alignment for 120 attempts, and nonzero TCP segment-payload observations on the monitored backend and client-facing tuples in all 120 attempts. These are not decoded HTTP body observations. Runner-level barrier outcomes still include 39 incomplete attempts. Packet presence does not prove application consumption or Varnish internal buffering/waiter state.

The separate Trickster instrumentation run directly recorded ten follower registrations across five T2 trials, all before origin gate release. Registration is direct call-site evidence, not proof of complete stream delivery. Instrumented/uninstrumented functional outcomes matched in this small comparison; latency deltas are descriptive only.

See the [Phase 15 cross-run stability and evidence reconciliation audit](research/phase-15/phase-15-cross-run-stability-and-evidence-reconciliation-2026-12-22.md) for run IDs, artifact digests, per-cell outcomes and interpretation limits. The next research priority is per-attempt reconciliation of runner, origin and TCP timelines, followed by a claim-driven audit of unsupported E01–E10 × proxy × phase cells.

### Phase 16 — Per-attempt runner/TCP chronology audit — complete

A new offline reconciler was tested against both the earlier successful Phase 14 run #25 and the latest PR-triggered Phase 14 artifact. In the latest run, 39 attempts missed the five-second T2 barrier; all 39 had nonzero TCP segment-payload observations on the published port 8084 tuple. In 35/39, the runner recorded `response_chunk_observed` only 1.186–1.686 ms after `schedule_observation_failed`; none emitted `leader_first_chunk_observed`. The earlier run showed the same event-order pattern in 13/15 timeouts.

This narrows the observation to late body-stream reads relative to the runner's five-second deadline. TCP metadata does not decode HTTP body bytes, and the capture host clock is not independently calibrated to process clocks; no internal Varnish mechanism is inferred. See the [Phase 16 per-attempt chronology audit](research/phase-16/phase-16-per-attempt-runner-tcp-chronology-audit-2026-12-22.md) and [reconciliation script](research/phase-16/reconcile_tcp_attempts.py).

### Phase 17 — T2 observation-timeout sensitivity — campaign pending

The Phase 17 design isolates the runner's client-observation deadline in the pinned Varnish 9.1.0 no-follower T2 fixture. It uses four existing first-chunk sizes (8, 16, 24 and 32 KiB), four observation windows (5,000, 6,000, 7,500 and 10,000 ms), and ten randomized cyclic blocks: 160 scheduled attempts total.

Only `timeouts_ms.follower_observation` is varied. Because the runner applies this setting to both leader-header and first-body-chunk observation, the summarizer records header events and timeout reasons separately. All incomplete attempts remain in their scheduled denominators. The campaign does not infer Varnish internal buffering or waiter state.

- [Phase 17 design and reproduction plan](research/phase-17/phase-17-design-and-reproduction-plan-2026-12-22.md)
- [Hash-pinned timeout matrix generator](research/phase-17/generate_timeout_matrix.py)
- [Attempt-level timeout summarizer](research/phase-17/summarize_timeout_matrix.py)
- [Phase 17 GitHub Actions workflow](../.github/workflows/v5-phase17-t2-timeout-sensitivity.yml)

The workflow is queued/running; no Phase 17 experimental result is claimed until its artifact has been inspected and reconciled.

## Research interpretation and limitations

- Request collapsing, streaming miss, cache-key partitioning and tenant isolation are established prior art.
- Results apply to exact synthetic scenarios, pinned builds and adapter configurations; they are not universal proxy vulnerability or safety claims.
- T0/T1/T2 are client-observable barriers, not universal internal proxy states.
- Origin request counts, shared IDs, cache HITs and response similarity do not prove internal follower attachment.
- Only the separate Trickster PCF instrumentation directly records AddClient registration at its call site; it does not prove complete stream delivery.
- The NGINX trusted-identity track is separate from the cross-proxy E10 study.
- Invalid, incomplete, timeout and unsupported cells remain documented; the full E01–E10 × proxy × phase matrix is not complete.

## Pull request and release state

All V5 work remains on [PR #18](https://github.com/trilochan-prabakar/REMNANT/pull/18). It must remain **open, draft and unmerged** unless explicit merge authorization is provided. Phase 10 did not create a public release or tag.
