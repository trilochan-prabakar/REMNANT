# REMNANT V5 — Phase 7 Research Plan

**Status:** P7.1–P7.8 bounded campaign closeout complete. Eight original valid five-trial E10 pilot cells plus four 100-trial Varnish T1 baseline/mitigation cells are audited. A 2026-12-11 Varnish T2 diagnostic added five valid five-trial size-variant cells (16/24/32 KiB; 25 trials/75 rows). Runs #84 and #94 direct-origin bypass controls completed both original 8 KiB T2 scenarios 5/5 each per run (60 valid rows across both runs, first chunks 0–1 ms), narrowing the timeout to the Varnish path or its interaction with the harness. Run #94 observed delivery-time `resp.is_streaming=true` on 26 responses. Run #99 TCP capture shows one mixed 8 KiB trial forwarded its first chunk immediately, while the next trial received only response headers before timeout even though Varnish had received the origin's first chunk. Runs #110/#121 show backend/client `Connection: close` are not reliable fixes. The original 8 KiB behavior is intermittent; exact mechanism and broader T2 confirmation remain open. The corrected curated ledger is 840 valid trials/2,520 recipient rows across 92 valid analysis reports. See [Phase 7 closeout](phase-7-closeout-2026-12-10.md) and [Varnish T2 diagnostic](varnish-t2-diagnostic-2026-12-11.md).
**Branch:** `research/v5-phase-6-advanced-proxies`
**Baseline:** Phase 6 adapter integration and baseline campaign exit, commit `8b96da35775d2abf5c9858a36813179914216902`.

## 1. Purpose

Phase 7 extends the existing V5 research question: how do proxy implementations handle heterogeneous per-recipient response eligibility when concurrent requests arrive at different phases of an in-flight upstream response, and do recipients receive a policy-eligible, representation-correct response?

Phase 7 does not reopen completed Phase 5 or Phase 6 adapter integration. It carries forward only the unclosed research cells and evidence limitations.

## 2. Confirmed baseline and carry-forward items

Phase 6 closeout records:
- Varnish 9.1.0: 13 pilot reports / 155 valid recipient rows; T0 mixed-tenant and Vary controls at 100 repetitions each; T1 produced 10/10 follower `correct_reuse`; T2 runner exited unsuccessfully without a valid analysis report.
- ATS 10.2.1 read-while-writer: 13 pilot reports / 155 valid rows; T0 controls at 100 repetitions; T1/T2 each produced 10/10 follower `correct_fallback` in the tested configuration.
- ATS isolated open-read-retry: four five-repetition pilot cells / 50 valid rows.
- Standard VSL, ATS metrics and origin correlation do not establish internal follower attachment.
- Phase 5 E10 progressive T1/T2 remains open; the homogeneous Trickster Progressive T2 diagnostic is not evidence for heterogeneous E10.

## 3. Research hypotheses

- **H7.1 — Per-recipient divergence:** under the same logical cohort, eligible and ineligible recipients can legitimately follow different response paths.
- **H7.2 — Phase sensitivity:** recipient arrival at T1 versus T2 can change whether a proxy reuses, partitions, validates or independently forwards.
- **H7.3 — Proxy-specific mechanisms:** outcomes differ across buffering, waitlist, progressive collapsed-forwarding, busy-object and read-while-writer implementations.
- **H7.4 — Evidence observability:** proxy-native instrumentation can distinguish true internal registration/attachment from client dispatch and origin correlation, without changing cache decisions or response delivery.

These are hypotheses, not findings.

## 4. Work packages

### P7.1 — Scope and baseline freeze
- Freeze this plan, links to the Phase 5/6 closeouts, the Phase 1 E01–E10 matrix, existing E10 progressive scenarios and acceptance gates.
- Keep scenario definitions versioned and separate from the frozen matrix.
- Record known proxy capability boundaries before execution.

### P7.2 — E10 scenario/control suite
- Audit the existing `E10-mixed-eligibility-progressive.example.yaml` and `...-t2.example.yaml`; do not duplicate them.
- Add or verify controls for all-eligible, all-ineligible, single-recipient baseline, same-tenant eligible follower and cross-tenant ineligible follower.
- Use explicit cacheability and policy controls; do not use `private` as a supposedly cacheable shared-response treatment.
- Keep protocol eligibility, representation compatibility and application policy independently identifiable.
- Preserve recipient-specific chunk variants and all existing release barriers.
- Require validation tests for scenario parsing, unique identities, context mapping, chunk counts and policy labels.

### P7.3 — Varnish T2 diagnosis
- Reproduce the historical failure against the exact pinned image/configuration and retain the runner exit/log/partial output. **Done:** original 8 KiB E10 T2 is intermittent; some runs produce complete five-trial reports and others fail at the client first-chunk barrier.
- Capture origin events and Varnish VSL to separate origin writes, backend fetch state and client-visible delivery. **Done:** VSL confirms `length stream`; the `insufficient bytes` fetch error follows runner cleanup/abort and is not the initial cause.
- Compare additive 16/24/32 KiB first-chunk diagnostic scenarios and a 4 KiB `fetch_chunksize` override. **Done:** five size-variant cells passed five trials each in run #74; 16/24 KiB also failed in earlier independent attempts, and the 4 KiB override did not remove 8 KiB failures.
- The root cause remains unresolved; do not claim a deterministic size threshold. Only count a rerun when a complete runner result and deterministic analysis report exist.
- Do not lower timeouts or relax acceptance just to turn the cell green; every diagnostic parameter change is versioned and recorded.

### P7.4 — Native attachment instrumentation feasibility
- Start with existing Trickster Progressive PCF AddClient evidence as the positive control.
- Assess Varnish 9.1 busy-object/waiter observability and ATS 10.2.1 transaction/cache APIs.
- Grade evidence A/B/C/U by the fact it proves; event registration is not automatically proof of successful stream delivery.
- Instrumentation must be observational, version-pinned and behavior-preserving. The homogeneous Trickster T2 positive-control outcome-equivalence gate passed with five repetitions per arm; latency was measured descriptively, while CPU/memory and randomized paired overhead remain open.
- No universal cross-proxy attachment event abstraction is assumed.

### P7.5 — Cross-proxy E10 experiments
- Execute only proxy/phase cells that can reach their declared client-observable barriers.
- Initial priority: Trickster Progressive T1/T2, Varnish T1/T2 after T2 diagnosis, ATS where the configured response/header/cacheability boundary allows RWW observation.
- NGINX, Squid and Trickster Basic remain buffering/waitlist/documented-window controls, not forced into unsupported progressive cells.
- Use single-recipient and homogeneous baselines, all-eligible/all-ineligible controls, and mixed cohorts.
- Pilot at least five independent repetitions; predeclare 30-repetition baseline and 100-repetition confirmation when failures or material effects justify it. The observed Varnish T1 tenant-boundary effect triggered a 100-repetition baseline-versus-tenant-partitioned confirmation.
- Randomize adapter/scenario order where practical; preserve seeds, exact config hashes and all invalid/inconclusive results.

### P7.6 — Statistical/comparative analysis
- Report planned, valid, invalid, unsupported and inconclusive counts separately.
- Report recipient outcomes, trial-level outcome rates, Wilson or exact binomial intervals, and latency median/IQR/p95 where the sample supports them.
- Do not treat recipient rows within one cohort as independent trials.
- Use paired/blocked comparisons only where runs are genuinely comparable; disclose proxy-specific mechanism differences.
- No AI/ML correctness oracle. Optional AI-assisted scenario proposal or failure clustering requires human review, frozen inputs and a measurable utility comparison.

### P7.7 — Registry and evidence audit
- Update capability registry only from audited artifacts.
- Link every claim to scenario, source revision, proxy digest/config, provenance manifest, raw event logs, recipient results, analysis report and artifact hash.
- Mark unsupported, failed and unvalidated cells explicitly.

### P7.8 — Closeout and paper contribution review
- Summarize research questions, findings, null/inconclusive results, limitations and reproducibility steps.
- Evaluate the integrated methodology as a narrowly scoped contribution; do not claim absolute novelty or universal proxy vulnerabilities.
- Produce a paper-ready results table and threat-to-validity section.

## 5. Acceptance gates

A research cell is valid only when:
1. Exact scenario/config/runtime provenance is captured before the run.
2. Phase transition is triggered by the declared observable event, not a sleep.
3. Complete raw runner and origin evidence is retained.
4. Every recipient has a deterministic outcome or an explicit inconclusive/invalid classification.
5. Analysis validates body/chunk sequence, digest, status, relevant headers, completion and policy eligibility.
6. Repetition and invalid-trial counts match the campaign manifest.
7. A second analysis pass or independent audit reproduces the summary.
8. No claim exceeds its evidence grade.

Workflow success means the workflow completed; it does not mean every cell passed.

## 6. Explicit non-goals

- Do not modify V1–V4 or root project behavior.
- Do not alter frozen E01–E10 semantics silently.
- Do not add a sixth proxy until existing E10 evidence gaps are materially resolved or a documented mechanism-specific justification is approved.
- Do not infer follower attachment from one origin request, same response hash, simultaneous dispatch or client timing alone.
- Do not force unsupported T1/T2 cells into correctness pass/fail categories.
- Do not use AI as ground truth.

## 7. Initial execution order

1. Complete P7.1 plan and link baseline decisions.
2. Audit existing E10 progressive scenarios and determine the smallest missing control set.
3. Add scenario-level validation/tests only where an actual gap is demonstrated.
4. Diagnose Varnish T2 with retained failure evidence.
5. Run a five-repetition E10 pilot on the strongest supported progressive target.
6. Expand only after pilot validity and observability are independently confirmed.
7. For Varnish T2, retain each original 8 KiB run, the 16/24/32 KiB diagnostics, direct-origin bypass controls, and backend/client connection-close arms as separate strata. Packet capture shows Varnish can receive the origin's first chunk but sometimes forwards no client body before the barrier, while `resp.is_streaming=true` is reported. Connection-close controls do not reliably resolve it. Pursue Varnish delivery/flush internals before confirmatory expansion.

## 8. Source records

- [Phase 5 closeout](../phase-5/phase-5-closeout-2026-12-10.md)
- [Phase 6 closeout audit](phase-6-closeout-audit-2026-12-10.md)
- [Phase 7.4 native attachment feasibility](p7-4-native-attachment-feasibility.md)
- [Phase 7 closeout and evidence audit](phase-7-closeout-2026-12-10.md)
- [Varnish T2 client-first-chunk diagnostic — 2026-12-11, updated with 2026-12-15 direct-origin control](varnish-t2-diagnostic-2026-12-11.md)
- [Phase 6 plan](phase-6-plan.md)
- [Phase 1 research specification](../phase-1/02-research-specification.md)
- [Frozen E01–E10 matrix](../phase-1/04-experiment-matrix.yaml)
- [Capability registry](../phase-1/03-proxy-capability-registry.yaml)
- [E10 progressive T1 scenario](../phase-1/examples/E10-mixed-eligibility-progressive.example.yaml)
- [E10 progressive T2 scenario](../phase-1/examples/E10-mixed-eligibility-progressive-t2.example.yaml)
- [Testing and acceptance](../phase-1/05-testing-and-acceptance.md)
- [Reproducibility and paper plan](../phase-1/06-reproducibility-and-paper.md)


## 9. Phase 7 execution and closeout

The bounded cross-proxy pilot, Varnish T1 100-repetition baseline/mitigation confirmation, homogeneous Trickster T2 instrumentation-equivalence control, and five additive Varnish T2 size-diagnostic pilot cells are recorded in [Phase 7 closeout](phase-7-closeout-2026-12-10.md). Phase 7 completion does not imply that every proxy/phase cell was executable or valid. The original 8 KiB Varnish T2 cells are intermittent: some complete reports exist and some runs fail at the client first-chunk barrier. Direct-origin bypass controls pass both schedules 5/5 with 30/30 valid rows. Run #99 TCP capture further localizes a failed mixed 8 KiB T2 transaction: the origin sends and Varnish acknowledges 8,267 body bytes, but the corresponding client TCP flow receives only a 433-byte response segment and no body payload before timeout. This localizes the stall to Varnish-side backend-response-to-client delivery; the internal Varnish state/mechanism and broader T2 confirmation remain open.


### Run #99 TCP delivery evidence

See [Varnish T2 diagnostic](varnish-t2-diagnostic-2026-12-11.md) and [Phase 7 closeout](phase-7-closeout-2026-12-10.md). The failed 8 KiB mixed T2 trial shows backend response bytes reaching Varnish and being acknowledged, while no response body bytes are emitted on the client TCP flow before the five-second runner timeout. Continue with VSL transaction-ID to TCP five-tuple correlation and targeted VCL/transaction-state isolation. Do not treat the current evidence as a confirmed product defect or exact root cause.


### Run #110 backend-connection-close diagnostic

Run #110 correlated VSL and TCP while forcing a fresh backend connection per fetch. Mixed 8 KiB passed 5/5 in that run, but all-ineligible 8 KiB failed trial 3 and its 8,264-byte first segment reached the client only at approximately 5.021 seconds, after the barrier. Run #121 did not reproduce the mixed 8 KiB success under either backend-close or client-close; all-ineligible 8 KiB passed 5/5 in both arms, while mixed 32 KiB passed 5/5. Neither connection-close variant is a reliable fix. The packet-level evidence localizes the intermittent gap to Varnish's backend-response-to-client delivery path, but the internal cause remains unresolved.


### Run #121 client-connection-close diagnostic

Run #121 forced `Connection: close` on client responses while retaining the ordinary backend behavior. All-ineligible 8 KiB T2 passed 5/5, but every cross-tenant follower row was `unauthorized_reuse`; mixed 32 KiB passed 5/5 with the same cross-tenant reuse outcome; mixed 8 KiB still timed out before the first body chunk, with 8,267 bytes arriving after the deadline. The ordinary Varnish arm in the same run passed both 8 KiB T2 schedules. Client-side keep-alive is therefore not a general fix. Keep the first-chunk delivery failure and tenant-isolation oracle as separate outcome dimensions.


### Run #141 pass-through cache-bypass control

Run #141 used Varnish `return(pass)` for every request after removing Authorization, bypassing cache lookup/object storage and request collapsing. The mixed 8 KiB T2 trial 1 timed out; the all-ineligible trial 1 passed but trial 2 timed out. In failed transactions, VSL showed `VCL_return pass`, `Fetch_Body ... length stream`, `FetchError straight insufficient bytes`, and the first body segment reaching the client only after the five-second deadline. This reproduces the intermittent stall without the cache-object/coalescing path and narrows the remaining question to Varnish backend-response/client-delivery or the origin-gate interaction. The same run's varnishtest step failed because the container could not locate `varnishd`; repair the test environment before interpreting its unit test. Nine other valid reports add 45 trials/135 rows, taking the curated ledger to 845/2,535.


Run #141 adds nine valid five-trial reports (45 trials/135 recipient rows) to the corrected pre-run #141 ledger of 840 valid trials/2,520 rows across 92 reports. The cumulative curated ledger is now **885 valid trials and 2,655 valid recipient rows across 101 valid analysis reports**. Partial pass-through schedules and the failed varnishtest substep are excluded from valid experiment counts.


### Run #150/#153: keep-alive isolation and strengthened VTC — 2026-12-15

Run #150 added backend-close, client-close, pass-through and a minimal VTC. Backend-close mixed 8 KiB passed 5/5 but all-ineligible remained partial; client-close and pass-through 8 KiB arms remained partial. Run #153 repeated the matrix: backend-close completed both 8 KiB schedules 5/5, but the oracle still found unauthorized reuse (5 mixed rows and 10 all-ineligible rows). Client-close and pass-through 8 KiB arms remained partial.

The VTC was strengthened from `recv 1` to `recv 8267` before releasing the remaining 186 bytes, repeated across two responses on the same client/backend keep-alive connections. Varnish 9.1.0 passed this isolated test. It does not model concurrent multi-tenant followers or the full origin-control gate, so it narrows but does not resolve the full-harness failure.

**Next:** isolate concurrency and eligibility from transport reuse. Add a controlled matrix with (a) one leader/no followers, (b) same-tenant follower only, (c) cross-tenant follower only, and (d) both followers, keeping the exact 8,267-byte first segment and origin gate fixed. Capture client and backend TCP streams plus VSL per cell. Preserve separate outcome dimensions: whether the leader's full first segment reaches the client before gate release, and whether follower representations satisfy the tenant oracle. Repeat backend-close only as a diagnostic stratum; do not promote it as a fix.
