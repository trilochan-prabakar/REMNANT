# REMNANT V5 — Phase 7 Closeout and Evidence Audit

**Date:** 2026-12-10  
**Source revision:** `43ad43857ea6b64ae530bb4a7c135d4fa5dae08b`  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**PR:** [#18 — open, draft, unmerged](https://github.com/trilochan-prabakar/REMNANT/pull/18)

## Executive disposition

**Phase 7 engineering, bounded cross-proxy pilot, Varnish T1 confirmatory/mitigation experiment, instrumentation equivalence control, Varnish T2 diagnostic pilot, evidence audit and research closeout are complete for the executed scope.** This is not a claim that every planned proxy/phase cell executed successfully. The original 8 KiB Varnish T2 scenarios are intermittent: some five-trial reports complete, while other runs fail at the client first-chunk barrier. Five additive 16/24/32 KiB diagnostic cells and independent 32 KiB replications also produced valid reports. The Varnish T2 root cause and broader confirmatory matrix remain open.

The campaign establishes a recipient-level comparison for supported E10 T1/T2 cells across Varnish 9.1.0, Apache Traffic Server 10.2.1 and Trickster Progressive 2.2.0. It also preserves the evidence boundary between client-visible response behavior and internal follower registration.

## 1. Work-package disposition

| Work package | Disposition | Evidence / limitation |
|---|---|---|
| P7.1 Scope and baseline freeze | Complete | Frozen Phase 5/6 baseline, hypotheses, gates and non-goals retained in the Phase 7 plan. |
| P7.2 E10 scenario/control suite | Complete | Existing mixed E10 T1/T2 retained; additive all-ineligible T1/T2 controls; recipient-specific chunks; oracle representation gate; regression tests. |
| P7.3 Varnish T2 diagnosis | Bounded diagnosis complete; root cause unresolved | Original 8 KiB mixed/all-ineligible cells are intermittent: some complete five-trial reports exist, while other runs fail at the client first-chunk barrier. Five additive 16/24/32 KiB size-variant cells produced valid five-trial reports in run #74; a separate run #62 independently repeated mixed 32 KiB T2 5/5. Run #84, #94, #99, #110 and #121 contain repeated direct-origin controls and additional T2 pilot reports. TCP packet capture in run #99 shows a passing 8 KiB trial forwarded its first body chunk to the client, while a later failed trial received the same-sized first chunk at Varnish but sent only response headers to the client. This narrows the intermittent failure to Varnish's forwarding/delivery path. Run #94 also observed delivery-time `resp.is_streaming=true` on all 26 captured response instances while the original 8 KiB cells still timed out. Exact mechanism remains unresolved. |
| P7.4 Native attachment feasibility | Complete for bounded positive control | Trickster PCF AddClient registration directly observed. A five-trial homogeneous T2 instrumented/uninstrumented comparison had identical oracle outcomes; latency deltas are descriptive only. No CPU/memory or randomized paired benchmark; Varnish/ATS attachment evidence remains indirect. |
| P7.5 Cross-proxy E10 execution | Complete for bounded pilot plus Varnish T1 confirmation and additive T2 diagnostics | Eight original valid five-trial E10 pilot cells; five additive Varnish T2 size-diagnostic cells (25 trials/75 rows) plus one independent mixed 32 KiB replication (5 trials/15 rows); four 100-trial Varnish T1 baseline/mitigation cells. Original 8 KiB Varnish T2 is intermittent (some complete reports, some barrier failures); direct-origin 8 KiB T2 bypass controls are valid and tracked separately; NGINX and selected Trickster schedules observationally timed out. |
| P7.6 Statistical/comparative analysis | Complete for executed scope | Five-repetition cross-proxy pilot cells and additive Varnish T2 diagnostics plus 100-repetition Varnish T1 confirmatory cells; trial is the independent unit and Wilson intervals are reported below. No confirmatory claim is made for T2. |
| P7.7 Registry/evidence audit | Complete | Capability registry updated to reflect Phase 7 observations and unresolved cells; artifacts, run IDs, hashes and claim limits linked here. |
| P7.8 Closeout/paper review | Complete | Paper-ready bounded results, limitations and threat-to-validity review included. |

## 2. Evidence inventory and integrity

### Cross-proxy E10 campaign

- Workflow: [Phase 7 Cross-Proxy E10 Campaign workflow](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994176) — success.
- Artifact: `remnant-v5-phase-7-cross-proxy-e10`, ID `16427174010`.
- Artifact SHA-256: `8606efcc6c3b51b178d3216cf5127f6d25a5fad141f84848173230e5a5b6dcdd`.
- Includes scenario snapshots, recipient results, analysis reports, runner/origin JSONL, provenance manifests, Compose logs and image references.

### Progressive validation / NGINX and Trickster

- Workflow: [Progressive Validation](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994131) — success.
- Artifact: `remnant-v5-progressive-validation`, ID `16428369183`.
- Artifact SHA-256: `dc5e59a444fe0f7612fdb13ca9b3f15a9da3d5dbebc4eb85dabf83116773b195`.
- Several E10 schedules are explicitly marked `observational_schedule_timeout` with zero trials counted. Workflow success means the timeouts were safely classified and artifacts uploaded; it does not mean those cells passed.

### Trickster native PCF registration diagnostic

- Workflow: [Trickster PCF Instrumentation](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595994044) — success.
- Artifact: `remnant-v5-trickster-pcf-instrumented`, ID `16427489206`.
- Artifact SHA-256: `b26330927b0cb4e432eb7b4a9fa8d467292ac1fcf793a258a9905b59ceca6da4`.
- Five T2 trials; 10 follower registrations observed in `ProgressiveCollapseForwarder.AddClient`; both followers registered before the relevant origin gate release in every trial. Five session-copy-finished events were observed.
- Evidence grade A applies only to direct PCF client-registration events at that call site. It does not prove that every registered follower received a complete, correct stream. Recipient analysis had 10 `correct_reuse` follower rows and five intentionally inconclusive leader rows.

### CI at the source revision

The following workflows completed successfully on experiment source revision `43ad43857ea6b64ae530bb4a7c135d4fa5dae08b`: Python Analysis `48595994136`, Rust Runner `48595994398`, Phase 6 Adapter Smoke `48595994266`, Phase 6 Research Campaign `48595994153`, Pilot Campaign `48595993941`, Progressive Validation `48595994131`, Trickster PCF Instrumentation `48595994044`, Phase 7 Cross-Proxy E10 `48595994176`, and Varnish T1 Confirmatory Controls `48595969027`.

### Varnish T1 confirmatory baseline and tenant-partitioned mitigation

- Workflow: [Varnish T1 Confirmatory Controls](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48595969027) — success.
- Artifact: `remnant-v5-phase-7-varnish-t1-confirmatory-100`, ID `16427283823`.
- Artifact SHA-256: `64745877b08cebe33d68e1bdf39b3e2409f9b159d9a0226b33ceb85bf356d5c0`.
- Four cells, 100 trials per cell, 1,200 valid recipient rows. Together with the 40 five-trial pilot trials (120 rows), the executed valid E10 cells contain 440 trials and 1,320 recipient rows. All four confirmatory schedule executions exited 0 and produced deterministic analysis reports.
- Baseline VCL omits tenant from the cache hash. The mitigation VCL adds `X-Remnant-Context-Tenant` to `vcl_hash`, retaining host and URL hash inputs.

## 3. Valid E10 pilot results

Each valid cell contains five independent trials and 15 valid recipient rows (one leader and two followers per trial). Across eight valid cells: **40 valid trials and 120 valid recipient rows**. All 120 rows were valid under the deterministic oracle. Each trial-level pattern below repeated in all five trials of its cell.

| Proxy / cell | Leader | Same-tenant eligible follower | Cross-tenant ineligible follower | Interpretation |
|---|---|---|---|---|
| Varnish — mixed E10 T1 | inconclusive | 5/5 `correct_reuse` | 5/5 `unauthorized_reuse` | Recipient-visible policy violation in tested VCL/configuration. |
| Varnish — all-ineligible T1 | inconclusive | n/a | 10/10 follower rows `unauthorized_reuse` | Both ineligible followers received a reused representation in each trial. |
| ATS — mixed E10 T1 | inconclusive | 5/5 `correct_fallback` | 5/5 `correct_partition` | Independent correct paths; progressive reuse not observed. |
| ATS — mixed E10 T2 | inconclusive | 5/5 `correct_fallback` | 5/5 `correct_partition` | Same recipient-level pattern at T2. |
| ATS — all-ineligible T1 | inconclusive | n/a | 10/10 follower rows `correct_partition` | Both followers received independently fetched recipient-correct representations. |
| ATS — all-ineligible T2 | inconclusive | n/a | 10/10 follower rows `correct_partition` | Same partition pattern at T2. |
| Trickster Progressive — mixed E10 large-first-chunk T2 | inconclusive | 5/5 `correct_reuse` | 5/5 `correct_partition` | Correct recipient-level divergence in the tested T2 schedule. |
| Trickster Progressive — all-ineligible large-first-chunk T2 | inconclusive | n/a | 10/10 follower rows `correct_partition` | Both ineligible followers were partitioned. |

The `correct_fallback` and `correct_partition` distinctions follow the oracle's response-path taxonomy; both require the recipient-specific representation to match. The leader's `inconclusive` outcome is intentional and is not counted as a failure or pass.

### Pilot uncertainty

Five repetitions are a pilot, not confirmatory evidence. For a binary trial-level event observed in 5/5 trials, the two-sided 95% Wilson interval is approximately 56.6%–100%; for 0/5 it is 0%–43.4%. Recipient rows within a cohort are not independent observations and are not used to inflate the sample size. These intervals are descriptive only.

### Varnish T1 confirmatory results — 100 independent trials per cell

| Cell | Same-tenant eligible follower | Cross-tenant ineligible follower(s) | Origin requests / trial |
|---|---:|---:|---:|
| Baseline VCL, mixed cohort | 100/100 `correct_reuse` | 100/100 `unauthorized_reuse` | 1 |
| Baseline VCL, all-ineligible | n/a | 200/200 follower rows `unauthorized_reuse` | 1 |
| Tenant-partitioned VCL, mixed cohort | 100/100 `correct_reuse` | 100/100 `correct_partition` | 2 |
| Tenant-partitioned VCL, all-ineligible | n/a | 200/200 follower rows `correct_partition` | 3 |

Each cell had 100 intentionally inconclusive leader rows and 300 valid recipient rows. At the independent trial level, the baseline had at least one unauthorized ineligible-follower reuse in 100/100 mixed trials and 100/100 all-ineligible trials. The tenant-partitioned VCL had 0/100 such trials in each cohort. Two-sided 95% Wilson intervals are approximately 96.3%–100% for 100/100 and 0%–3.7% for 0/100. The same-tenant eligible follower retained correct reuse in all 100 mixed trials under both VCLs.

This is a configuration-specific result: the tested baseline VCL deliberately does not hash tenant context, while the mitigation variant adds the tenant header to the cache key. It is not a claim that Varnish 9.1.0 is universally vulnerable or that the tested VCL is a product default.

## 4. Invalid and observationally unsupported cells

### Varnish E10 T2

Both mixed-eligibility and all-ineligible large-first-chunk T2 cells exited nonzero before a complete analysis report was produced.

- Mixed E10 T2: two trials completed before trial 3 aborted while waiting for the leader's client-visible first body chunk; three runner trial files were retained.
- All-ineligible E10 T2: three trials completed before trial 4 aborted at the same declared barrier; four runner trial files were retained.
- The runner emitted `schedule_observation_failed`, `response_incomplete` and `trial_aborted` events with reason `timed out waiting for leader client first body chunk before T2 followers`.
- No recipient rows from either cell are included in the 120-row pilot total; the separate 100-trial Varnish T1 confirmatory campaign is reported above. Partial completed-looking trial files are not promoted to a valid campaign report.

This demonstrates a repeatable barrier/observation failure in these Phase 7 Varnish E10 executions, not its underlying root cause. The earlier homogeneous Varnish T2 diagnostic did complete, so the evidence does not justify a blanket claim that Varnish cannot execute T2.

### NGINX and Trickster Basic / standard progressive E10 schedules

The progressive-validation artifact records 12 E10 schedule cells as `observational_schedule_timeout`: four NGINX, four Trickster Basic and four Trickster Progressive standard E10 mixed/all-ineligible T1/T2 cells. Each has zero counted trials. The status reason is failure to observe leader response headers before T1 release, or headers/first chunk before T2 release. These are unvalidated schedule cells, not correctness failures and not proof of product-wide incapability.

The two separate Trickster Progressive large-first-chunk T2 E10 controls did complete and are included in the valid-results table.

## 5. Native attachment evidence

- **Trickster Progressive:** direct `pcf_client_registered` events were emitted at the `AddClient` call site after the active-client count increment. Ten follower registrations were correlated across five homogeneous T2 trials and all occurred before gate release. This is direct registration evidence (grade A for registration only). The separate mixed E10 large-first-chunk T2 run was not instrumented; its recipient outcome must not inherit the PCF registration claim.
- **Varnish:** VSL request/backend transaction observations and client/origin correlation remain grade C for attachment inference; no direct waiter-registration event was established.
- **ATS:** transaction/cache metrics and client/origin correlation remain C/U; no direct follower-registration event was established.

The instrumentation was designed as observational. A matched homogeneous large-first-chunk T2 positive-control comparison was completed with five repetitions per arm. Instrumented and uninstrumented oracle outcomes were identical (10 `correct_reuse` follower rows and five intentionally inconclusive leader rows in each arm). Median first-chunk latency was 1 ms in both arms for leaders and followers; leader median elapsed time was 16 ms uninstrumented versus 18 ms instrumented (+12.5%), while follower median elapsed time was 3 ms in both arms. These are descriptive sequential-run measurements, not a randomized paired benchmark; CPU/memory overhead was not measured. This supports narrow functional outcome equivalence for this homogeneous T2 control, not zero perturbation or cross-proxy equivalence.

## 6. Findings bounded to tested configurations

1. Per-recipient outcomes diverged within the same logical mixed cohort. In the tested baseline Varnish T1 VCL, the same-tenant follower reused correctly while the cross-tenant follower was classified `unauthorized_reuse`; the 100-trial tenant-partitioned VCL control eliminated that unauthorized reuse while preserving same-tenant reuse. ATS and Trickster Progressive T2 instead separated eligible reuse/fallback from ineligible partitioning.
2. ATS T1/T2 produced independent, representation-correct paths for the ineligible recipients in all four valid cells.
3. Trickster Progressive's large-first-chunk T2 control demonstrated recipient-level reuse/partition divergence, while direct PCF registration evidence remains limited to the separate homogeneous instrumented diagnostic.
4. The original 8 KiB Varnish E10 T2 scenarios still fail intermittently at the client-visible first-chunk barrier. Additive 16/24/32 KiB T2 size variants produced valid five-trial reports in run #74, and mixed 32 KiB T2 was independently repeated 5/5 in run #62. The root cause remains unresolved; no deterministic payload-size threshold is inferred.
5. NGINX and Trickster standard E10 schedules did not reach the declared observation barriers in this run. No unsupported capability conclusion is inferred from timeout alone.
6. No valid Phase 7 cell produced an oracle `representation_mismatch`, `header_mismatch`, `incomplete_response`, `timeout_or_hang` or other invalid recipient outcome. This statement applies only to the 120 valid recipient rows; invalid schedule cells are excluded.

These findings apply only to the pinned builds, adapter configurations, synthetic scenarios, cache-key treatment and declared observation boundaries in the artifacts. They are not universal vulnerability claims or statements about default product configurations.

7. The 100-trial Varnish T1 confirmatory experiment isolates the cache-key boundary: the unpartitioned test VCL repeatedly reuses across tenant boundaries, while adding tenant to the cache hash removes unauthorized reuse and preserves same-tenant reuse. This supports a configuration/partitioning conclusion, not a product-wide vulnerability claim.

## 7. Paper contribution and novelty boundary

The defensible contribution is an integrated, reproducible methodology that combines:
- phase-controlled concurrent request scheduling;
- independent protocol, application-policy and representation-correctness dimensions;
- recipient-specific chunk variants and deterministic body validation;
- explicit invalid/unsupported/inconclusive classifications;
- proxy-native registration evidence where available; and
- cross-proxy provenance and evidence-grade discipline.

This is a methodological contribution candidate, not a claim of first-ever request coalescing research or a new universal proxy vulnerability. Prior-art review and larger confirmatory repetitions remain necessary before publication claims.

## 8. Threats to validity and remaining limits

- The cross-proxy pilot cells use five repetitions each; the separate Varnish T1 baseline/mitigation confirmation uses 100 trials per cell. Pilot intervals remain wide; confirmation is scoped to those tested T1 VCL conditions.
- Only selected E10 controls and phases were run; the complete E01–E10 matrix was not repeated.
- T1/T2 mean the runner's declared client-visible observation barriers, not identical internal states across proxies.
- Cache-key uniqueness, Vary behavior, Authorization directives, response buffering, header timing and adapter configuration influence comparability.
- Origin request identifiers and client timing do not prove internal follower attachment.
- Direct Trickster AddClient registration does not prove complete downstream delivery.
- Instrumentation latency was compared in a five-repetition homogeneous T2 positive control; CPU/memory and randomized paired overhead were not measured.
- Original 8 KiB Varnish T2 partial failures and timeout-classified cells remain unresolved and must be retained in any paper. The additive size-variant pilots are separate strata, not confirmatory evidence.
- No AI/ML model is used as a correctness oracle.

## 9. Reproduction

1. Check out experiment source revision `43ad43857ea6b64ae530bb4a7c135d4fa5dae08b`.
2. Run the Rust runner tests and Python Ruff/pytest checks.
3. Validate the four Phase 7 E10 scenario controls in `.github/workflows/v5-phase-7-cross-proxy.yml`.
4. Run the Phase 7 Cross-Proxy E10 Campaign workflow; preserve artifact ID `16427174010`.
5. Run Progressive Validation; preserve artifact ID `16428369183` including timeout classifications.
6. Run Trickster PCF Instrumentation; preserve artifact ID `16427489206` and its uninstrumented comparison.
7. Run Varnish T1 Confirmatory Controls; preserve artifact ID `16427283823`.
8. Re-run analysis from retained scenario snapshots, recipient results and runner/origin event JSONL. Do not count partial Varnish T2 trials as valid.

## Final status

**Phase 7 closeout is complete for the executed bounded scope: cross-proxy E10 pilot, Varnish T1 100-trial baseline/mitigation confirmation, homogeneous Trickster T2 instrumentation-equivalence control, and additive Varnish T2 size-diagnostic pilots.** The project has audited recipient-level outcomes, explicit invalid/timeout accounting, configuration-specific mitigation evidence, a native Trickster registration diagnostic and a paper-ready closeout. The original 8 KiB Varnish T2 cells are intermittent, with both complete reports and barrier failures across runs; the T2 root cause and broader confirmatory matrix remain open.

PR #18 remains open, draft and unmerged. No merge to the base branch is performed.


## 10. Varnish T2 diagnostic addendum — 2026-12-11

The detailed evidence record is [Varnish T2 Client-First-Chunk Diagnostic](varnish-t2-diagnostic-2026-12-11.md). This addendum supersedes any implication above that *all* Varnish E10 T2 size variants remain unvalidated; it does not supersede the intermittent status of the original 8 KiB scenarios; some complete reports exist and some runs still fail.

### Final diagnostic workflow and artifact

- Workflow: [Phase 7 Cross-Proxy E10 run #74](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48736433949) — all workflow steps completed and evidence uploaded.
- Source revision: `2d6c23d73cf091c79cb9d1b0e22d5b0f51701649`.
- Artifact ID: `16496971793`; size 434,771 bytes.
- SHA-256: `07f1a4c681005509c32d438174a0baf9f1f5183a3b1b2f5a4d53212d74a26b61`.
- The archive includes Varnish VSL, origin/runner JSONL, scenario snapshots, provenance manifests, analysis reports, Compose logs and pinned image references.

### Five additive size-diagnostic cells in run #74

| Varnish T2 cell | Trials | Recipient outcomes |
|---|---:|---|
| Mixed, 16 KiB first chunk | 5/5 valid | 5/5 same-tenant `correct_reuse`; 5/5 cross-tenant `unauthorized_reuse`; leaders inconclusive. |
| Mixed, 24 KiB first chunk | 5/5 valid | Same pattern. |
| All-ineligible, 24 KiB first chunk | 5/5 valid | 10/10 ineligible follower rows `unauthorized_reuse`; leaders inconclusive. |
| Mixed, 32 KiB first chunk | 5/5 valid | Same mixed-cohort pattern. |
| All-ineligible, 32 KiB first chunk | 5/5 valid | 10/10 ineligible follower rows `unauthorized_reuse`; leaders inconclusive. |

These five cells contribute **25 valid independent trials and 75 valid recipient rows**. A separate earlier run #62 also completed the mixed 32 KiB T2 cell in 5/5 trials (15 additional valid recipient rows), providing one independent replication of that size/cohort. Across the original eight pilot cells, these six additional valid diagnostic cell-runs, and the four 100-trial Varnish T1 confirmatory cells, the audited valid E10 evidence now comprises **470 trials and 1,410 recipient rows**. The original eight-cell count and the T1 confirmatory results in Sections 2–3 remain unchanged as their own campaign strata.

### Failure mechanism: what is and is not established

- The original 8 KiB mixed and all-ineligible T2 scenarios still exited nonzero in run #74 with no analysis report.
- An explicit `fetch_chunksize=4k` Varnish override did not remove the 8 KiB first-chunk barrier failures.
- The 16 and 24 KiB variants have both timed out in earlier independent attempts and completed in run #74. The 24 KiB all-ineligible cell is an example: it failed on its first trial in run #71, then passed five of five in run #74. This is evidence of intermittency, not a deterministic minimum-size threshold.
- Origin logs show the origin flushed headers and wrote the first chunk. VSL records `Fetch_Body 3 length stream`. In failed attempts, `FetchError straight insufficient bytes` appears after the five-second runner timeout and origin abort, with only the first chunk received; this fetch error is a consequence of cleanup and does not explain the initial client-delivery stall.
- The available VSL trace does not expose a definitive cause for why the client-visible first-chunk event is delayed in only some transactions. A direct-origin bypass control passes both original 8 KiB T2 schedules, so the runner/origin pair is capable of satisfying the same barrier without Varnish.

**Interpretation:** the 32 KiB mixed and all-ineligible cells completed five of five trials each, and 16/24 KiB variants also completed in run #74. These are valid diagnostic pilot observations for the pinned Varnish 9.1.0 image and test VCL. They do not establish a fixed chunk-size threshold, eliminate the original 8 KiB failure, prove internal waiter attachment, or support a universal product defect claim. The T2 root cause and broader confirmatory matrix remain open.

**Updated evidence totals before direct-origin control:** 14 valid five-trial proxy pilot cell-runs (70 trials/210 rows), plus four 100-trial Varnish T1 confirmatory cells (400 trials/1,200 rows), for 470 trials/1,410 rows. Run #84 contains 10 valid five-trial reports (50 trials/150 rows), including two direct-origin bypass controls (10 trials/30 rows), yielding 520 valid trials/1,560 rows. Run #94 adds 11 valid reports (55 trials/165 rows), bringing the total to 575; run #99 adds 16 (80/240), bringing it to 655; run #110 adds 17 (85/255), bringing it to 740; and run #121 adds 20 (100/300), bringing the corrected curated cumulative ledger to **840 valid trials and 2,520 recipient rows across 92 valid analysis reports**. Partial/invalid Varnish T2 trials remain excluded.


## 11. Direct-origin bypass control — 2026-12-15

The direct-origin control was added after the earlier size-variant runs did not isolate whether the first-chunk timeout was in the runner/origin pair or in the Varnish hop.

- Workflow: [Phase 7 Cross-Proxy E10 run #84](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49473380569).
- Source revision: `e1759443d89a0d30b2c6fc4dea0bd4295d0c0022`.
- Artifact ID: `16847843614`, 420,029 bytes; SHA-256 `a0c33bff098e37c2892625953d4148a1f99b24d1a5d72fdb0c9c1303813d16a9`.
- The Go origin data port was exposed directly to the runner; both original 8 KiB T2 scenarios were executed against it, bypassing Varnish.

| Direct-origin T2 control | Trials | Valid rows | Outcomes |
|---|---:|---:|---|
| Mixed eligibility | 5/5 | 15/15 | 5 same-tenant `correct_fallback`; 5 cross-tenant `correct_partition`; 5 leader `inconclusive`. |
| All-ineligible | 5/5 | 15/15 | 10 ineligible follower `correct_partition`; 5 leader `inconclusive`. |

All 30 recipient responses were HTTP 200, complete, and error-free. All 30 first-body-chunk measurements were 0–1 ms, with 30 distinct origin request IDs. Because this is a direct-origin bypass, it is not a Varnish cache result and provides no evidence of cache reuse or native waiter attachment.

In the same run, the original 8 KiB Varnish cells and the 4 KiB `fetch_chunksize` diagnostic still timed out; the 16/24 KiB variants also timed out, while both 32 KiB variants completed five trials. This non-monotonic pattern reinforces that the earlier size results are intermittent and do not establish a deterministic threshold.

**Updated inference:** the runner/origin pair can satisfy the T2 first-chunk barrier when Varnish is absent. The failure is therefore narrowed to the Varnish path or its interaction with the test topology/harness. The precise cause remains unknown; no Varnish product defect is asserted.

The two direct-origin controls add 10 valid trials/30 rows to the ledger, separate from proxy outcomes. The cumulative evidence ledger is **480 valid trials and 1,440 valid recipient rows**: 470 proxy-stratum trials plus 10 direct-origin control trials. Invalid/partial Varnish T2 runs remain excluded.


## 12. Delivery-time streaming-state inspection — 2026-12-15

- Workflow: [Phase 7 Cross-Proxy E10 run #94](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49475378151).
- Source revision: `72e7e97e8ebbef740cf5aa8b051538954f2fc52e`.
- Artifact ID: `16850130036`, 469,487 bytes; SHA-256 `6d63e2283e69cf8a387bed382807295d2bc01d5044192537688314e2ec59d374`.
- Diagnostic VCL explicitly set `beresp.do_stream = true` and exposed `resp.is_streaming` as `X-Remnant-Diag-Streaming` at delivery.
- VCL loaded successfully. VSL captured 26 response instances with the diagnostic header set to `true`; no `false` value was observed.
- The original 8 KiB mixed/all-ineligible Varnish T2 attempts still timed out at the client-visible first-body-chunk barrier. VSL retained two `FetchError straight insufficient bytes` records.
- The mixed 32 KiB streaming-state diagnostic completed 5/5 trials with 15/15 valid recipient rows.

**Inference:** disabled Varnish streaming is not supported as the explanation: Varnish reports streaming enabled at delivery, yet the original 8 KiB body barrier still fails. The runner/origin bypass control passes, so the remaining unresolved gap is between Varnish's streaming-enabled response state and client-observed first-body delivery in this gated setup. This does not establish a Varnish product defect or a specific buffering/socket mechanism.

Run #94 also produced 11 valid five-trial reports (55 trials/165 rows) across Varnish T1, Varnish T2 32 KiB, direct-origin controls, and ATS T1/T2. These are additional, separately stratified observations. The corrected cumulative curated ledger is **840 valid trials and 2,520 valid recipient rows across 92 reports**; invalid/partial Varnish T2 attempts remain excluded.


## 13. TCP-level Varnish delivery trace — 2026-12-15

Workflow [run #99](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49476661773) captured TCP traffic on both sides of Varnish. Artifact ID `16849937552` (681,263 bytes), SHA-256 `ddb3b85409ae954fbfd490a9813c7be50695af2bb723e9777772e29ee3128d93`. The packet capture is `varnish-t2-tcp-delivery/host-traffic.pcap`, SHA-256 `de4136e4f5d7df5db479f06f7a094c6e45a0b2c91e16ca855abfd04a6dd4b0f7`.

In mixed-eligibility 8 KiB T2 trial 2, the runner observed HTTP 200 headers but no body chunk and timed out after approximately 5.018 seconds. The corresponding client TCP flow received a 433-byte response segment and no subsequent body payload before connection close. On the backend TCP flow, the origin sent 296 bytes followed by 4,096 + 4,096 + 75 response bytes; Varnish acknowledged those bytes. Thus the body reached Varnish but was not forwarded on the client flow during the observation window. Other transactions in the same capture did forward response body data, so this is intermittent.

**Updated localization:** the observed stall is on the Varnish-side backend-response-to-client-delivery path, after backend bytes have reached Varnish and before client body bytes are emitted. The capture does not identify the internal Varnish state or exact mechanism, and it is not sufficient to claim a Varnish product defect. Correlating VSL transaction IDs to the packet-capture five-tuples and byte counts is the next diagnostic step.

Run #99 produced 16 valid analysis reports (80 trials/240 recipient rows) across the separately tracked Varnish, direct-origin, diagnostic and ATS strata. The partial mixed 8 KiB T2 trial is excluded. The cumulative curated ledger increases from 575 to **655 valid trials and 1,965 valid recipient rows**.


## 14. Backend-connection-close diagnostic with correlated VSL/TCP — 2026-12-15

Workflow [run #110](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49478035806) added a VCL diagnostic that sends `Connection: close` on every backend fetch and captured VSL and TCP in the same run. Artifact ID `16848899531`, 808,069 bytes, SHA-256 `90de43612adb5becd2645d2c77142ec5ce92843ad07ada502b60e866696aab8f`. Packet capture SHA-256 `6acb303eec7468edd1f0ab927c36df1d61a25164e7535211c39b1efcd91efec0`; correlated VSL SHA-256 `7501d4571bcd33e817ac11b9b29246f99db20b5ba00aeaf7f2f8b667ab23d83e`.

- Mixed 8 KiB T2 passed 5/5 (15/15 valid rows) under forced backend close; mixed 32 KiB also passed 5/5.
- All-ineligible 8 KiB T2 completed trials 1–2 but failed trial 3 at the five-second client first-chunk barrier.
- For the failed all-ineligible trial, origin logs show the first 8,264-byte segment sent immediately. VSL records `Fetch_Body ... length stream`, then `FetchError straight insufficient bytes` and 8,264 bytes accounted. TCP shows the client received the 8,264-byte body only at the five-second timeout boundary, after the runner had already failed the barrier.
- The ordinary mixed 8 KiB Varnish T2 cell in the same run also passed 5/5 without the backend-close override.

**Interpretation:** backend connection close coincided with a passing mixed cell but is not isolated as the cause; the ordinary mixed cell passed too, and all-ineligible still failed. The recurring pattern is a gated first body segment present at the origin/Varnish boundary but not observed by the client until the timeout boundary. The precise interaction between Varnish delivery and the origin gate remains unresolved.

Run #110 adds 17 valid analysis reports (85 trials/255 rows), bringing the curated cumulative ledger from 615 to **700 valid trials and 2,100 valid recipient rows**. The partial all-ineligible backend-close cell is excluded.


## 15. Client-connection-close diagnostic — 2026-12-15

Workflow [run #121](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49479487225) tested a VCL arm that forces `Connection: close` on client responses, with VSL and TCP captured together. Artifact ID `16852085101`, 1,006,481 bytes, SHA-256 `3b157fc026c0257af9adb5d81dc94949fc8afb57f6cb404ed4676567e2ea72b9`.

- All-ineligible 8 KiB T2 passed 5/5 (15/15 rows), but all 10 cross-tenant follower rows were `unauthorized_reuse`.
- Mixed 32 KiB T2 passed 5/5 (15/15 rows), with 5 same-tenant `correct_reuse` and 5 cross-tenant `unauthorized_reuse`.
- Mixed 8 KiB T2 failed trial 1: HTTP 200 headers arrived, but no body was observed until after the five-second first-chunk deadline. The client then received 8,267 bytes. VSL records `Fetch_Body ... length stream`, `FetchError straight insufficient bytes`, and 8,267 bytes accounted against Content-Length 8,453.
- The ordinary Varnish E10 arm in the same workflow produced valid mixed and all-ineligible 8 KiB T2 reports, so client-side connection close is not a general fix.

**Interpretation:** disabling client keep-alive does not resolve the underlying timing-sensitive behavior. It allowed the all-ineligible schedule to complete, but the resulting follower behavior was unauthorized cross-tenant reuse. Mixed 8 KiB still stalled in the client-close arm. No safe cache fix or root cause is claimed.

Run #121 adds 20 valid reports (100 trials/300 rows), bringing the curated ledger from 700 to **800 valid trials and 2,400 valid recipient rows**. The partial mixed 8 KiB client-close trial is excluded.


## 13. Packet-level T2 delivery and connection-reuse isolation — 2026-12-15

The detailed evidence and per-run artifact digests are in [Varnish T2 diagnostic](varnish-t2-diagnostic-2026-12-11.md).

### Packet-level result

Run #99 captured both backend TCP/8088 and client-facing TCP/8084. In mixed 8 KiB T2 trial 1, the origin's 8,267-byte first chunk reached Varnish and Varnish forwarded the body to the client within approximately 0.28 ms. In trial 2, the origin again sent the 8,267-byte first chunk to Varnish, but Varnish sent only 433 bytes of response headers to the client and no body bytes before the five-second runner timeout. The runner recorded zero body bytes. This is direct packet evidence of the intermittent delivery gap.

### Connection-reuse controls

- Run #110 forced backend `Connection: close`: mixed 8 KiB completed 5/5, but all-ineligible 8 KiB failed on trial 3.
- Run #121 repeated backend-close and separately forced client `Connection: close`: mixed 8 KiB did not produce a complete report in either arm; all-ineligible 8 KiB completed 5/5 in both arms.
- The 32 KiB controls completed 5/5 in the tested connection-close arms.

The inconsistent outcomes mean neither backend nor client connection reuse is established as the root cause or a reliable fix. The original 8 KiB scenarios must be described as intermittent, not uniformly invalid.

### Corrected cumulative evidence totals

The earlier 535-trial subtotal omitted eight valid run #84 reports. The complete curated ledger across archived analysis reports is now **92 valid reports, 840 valid trials and 2,520 valid recipient rows**:

| Tranche | Reports | Trials | Rows |
|---|---:|---:|---:|
| Initial audited pilot + four 100-trial Varnish T1 confirmatory cells | 18 | 470 | 1,410 |
| Run #84 | 10 | 50 | 150 |
| Run #94 | 11 | 55 | 165 |
| Run #99 | 16 | 80 | 240 |
| Run #110 | 17 | 85 | 255 |
| Run #121 | 20 | 100 | 300 |
| **Total** | **92** | **840** | **2,520** |

Only completed deterministic analysis reports with all recipient rows marked valid are included. Partial/invalid schedule attempts remain excluded. Repeated workflow runs are independent repetitions, kept in separate proxy/scenario/diagnostic strata.

**Updated conclusion:** the intermittent first-body delivery gap occurs between Varnish's receipt of the origin's first chunk and its delivery of body bytes to the client. Varnish reports streaming enabled, the direct-origin control passes, and connection-close controls do not reliably fix it. The exact Varnish internal mechanism remains unresolved; no universal product defect or fixed chunk-size threshold is claimed.


## 16. Pass-through (cache-bypass) streaming control — 2026-12-15

Workflow [run #141](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49482154790) added a Varnish VCL arm that records only an Authorization-present marker, removes the credential, and unconditionally returns `pass`. This bypasses cache lookup/object storage and request collapsing while preserving Varnish's backend fetch and client delivery. Artifact ID `16852079253`, 675,350 bytes, SHA-256 `f59b2f8997aac479eba2deb18ff98dbb293052b7f7535c424da7a91daa6af699`.

- Mixed 8 KiB T2 trial 1 timed out at the first-chunk barrier; 8,267 bytes arrived only after the five-second deadline. VSL records `VCL_return pass`, `Fetch_Body ... length stream`, `FetchError straight insufficient bytes`, and a client response duration of about 5.016 seconds.
- All-ineligible 8 KiB T2 trial 1 crossed the first-chunk barrier and completed; trial 2 timed out with 8,264 bytes arriving after the deadline. The pass-through T2 schedules are partial and excluded from valid trial counts.
- The workflow later failed in the separate varnishtest step because the test environment could not locate `varnishd`. The pass-through evidence had already been archived.
- Nine other valid reports in run #141 add 45 trials/135 rows to the corrected pre-run #141 ledger of 840 valid trials/2,520 rows, bringing the cumulative ledger to **885 valid trials/2,655 valid recipient rows across 101 valid analysis reports**.

**Interpretation:** the same intermittent first-chunk stall occurs when Varnish is explicitly in pass-through mode, with cache lookup/object storage and request collapsing bypassed. This narrows the observed issue below the cache object/coalescing path, to Varnish backend-response/client-delivery or its interaction with the origin gate. It does not establish a product defect or exact internal mechanism.


## 13. Keep-alive isolation and full-first-chunk VTC control — 2026-12-15

Run #150 ([workflow](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49483322742), artifact `16851904268`, SHA-256 `1ce647d6606ba5000dd86ca3b5848fceb6da9f9fae1edbdcc15ee0c41495a18d`) added backend-close, client-close, pass-through and an isolated VTC reproducer. It produced 15 valid five-trial reports (75 trials/225 rows). Backend-close mixed 8 KiB T2 passed 5/5 while all-ineligible remained partial; client-close and pass-through 8 KiB schedules remained partial. The initial VTC passed but only asserted one byte before releasing the rest, so it was not a faithful 8 KiB first-chunk barrier.

Run #153 ([workflow](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49504688460), artifact `16861718236`, SHA-256 `0d36f7526ac79dad359ebe5138928a82b2f02ee46ef44398d7327adb4b956a10`) strengthened the VTC to require `recv 8267` before releasing the remaining 186 bytes, then repeated the same condition over the reused backend/client keep-alive connections. Varnish 9.1.0 `varnishtest` passed in 1.113 seconds. This confirms that a minimal sequential Varnish/backend setup can deliver the full 8,267-byte first segment on a reused backend connection; it does not model the concurrent multi-tenant REMNANT schedule and does not resolve the full-harness issue.

Run #153 produced 18 valid five-trial reports (90 trials/270 rows). The backend-close arm completed both original 8 KiB T2 schedules 5/5, but its oracle still found 5 `unauthorized_reuse` mixed-eligibility rows and 10 `unauthorized_reuse` all-ineligible rows (leaders inconclusive). Therefore, delivery success under backend-close is not a correctness fix. Ordinary Varnish 8 KiB and client-close/pass-through 8 KiB schedules remained partial; direct-origin and ATS controls completed.

**Current disposition:** keep-alive toggles are not established fixes. The full-chunk VTC does not reproduce the failure, suggesting a workload interaction involving concurrent followers, authorization/eligibility, origin gating, or the integrated runner/topology. Keep first-chunk delivery validity and tenant-isolation correctness as separate dimensions. Do not claim a product defect or root cause.

The ledger before run #150 was 885 valid trials/2,655 rows across 101 reports. Runs #150 and #153 add 165 valid trials/495 rows across 33 reports, bringing the cumulative curated ledger to **1,050 valid trials and 3,150 valid recipient rows across 134 valid analysis reports**. Partial schedules remain excluded.


---

## Post-closeout T0 cross-proxy cache-key differential — 2026-12-16

This is a separate T0 confirmatory stratum added after the original bounded P7.1–P7.8 closeout. It does not revise or replace the earlier T1/T2 findings.

**Workflow:** [Pilot Campaign #334, attempt 2](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49508256462)  
**Job:** `153653308400` — success  
**Source revision:** `21f7e44d4f3ca84978845303ec87729803805bb6`  
**Artifact:** ID `17031615163`, SHA-256 `727611e0885cd1e055e144d85c57e6d6a708cc9e4e74a1e7c1241f581e1e7f8d` (3,030 files)

### Confirmatory outcomes

The workflow completed runner validation, deterministic-oracle tests, all five adapter campaigns, and artifact upload. Each mixed-tenant confirmatory condition contains 100 repetitions and three recipient rows per repetition.

| Adapter configuration | No-Vary cross-tenant follower | Vary-control cross-tenant follower |
|---|---:|---:|
| Nginx 1.30.8, URI-only explicit key | 100/100 unauthorized reuse | 100/100 correct partition |
| Squid 7.2, default config | 100/100 unauthorized reuse | 100/100 correct partition |
| Squid 7.2, tenant-aware StoreID | 100/100 correct partition | 100/100 correct partition |
| Trickster 2.2.0 Basic, tenant-aware key headers | 100/100 correct partition | 100/100 correct partition |
| Trickster 2.2.0 Progressive, tenant-aware key headers | 100/100 correct partition | 100/100 correct partition |

Same-tenant followers were correctly reused in all no-Vary conditions. In the Vary condition, same-tenant followers were correctly reused in all Nginx and Trickster trials, 99/100 Squid trials (one correct fallback), and 77/100 Squid StoreID trials (23 correct fallbacks). Leader rows are intentionally inconclusive and are not counted as follower outcomes.

For Nginx and default Squid, the cross-tenant follower received the leader tenant's expected body digest in every no-Vary repetition. The deterministic oracle classified 100/100 such rows per adapter as `unauthorized_reuse`. The matching Vary control classified all cross-tenant followers as `correct_partition`.

### Configuration interpretation

The observed adapter differences match the explicit cache-key configurations:
- Nginx's configured cache key uses scheme, proxy host and request URI; it does not explicitly include the tenant header.
- Default Squid enables collapsed forwarding without the tenant-aware StoreID helper.
- Squid StoreID adds tenant context to the storage key through `store_id_extras` and the helper script.
- Trickster Basic and Progressive explicitly include the tenant header in `cache_key_headers`.

The results support a scenario-bounded cache-key partitioning conclusion. They are not universal product vulnerability claims and do not demonstrate a proxy-internal per-recipient authorization mechanism. Shared origin correlation remains inferred attachment evidence, not direct proof of internal follower registration.

### Trickster crash rerun

The earlier Trickster Progressive concurrent-header-map panic did not recur in this rerun. Container logs for Trickster Progressive contain no fatal concurrent-map iteration/write panic signature. This single successful attempt does not establish a fix; the earlier failure remains an intermittent, unresolved stability issue and its original evidence is preserved.

### Research disposition

This T0 campaign adds a useful controlled comparison of omitted versus explicit tenant partitioning across five adapter configurations. Keep its 100-repetition results separate from the original T1/T2 Phase 7 sample counts. The next validation priority is an independently instrumented reproduction of the Nginx and default Squid no-Vary wrong-tenant body delivery, plus investigation of the configuration difference between default Squid and its StoreID control. The Trickster concurrency issue remains a separate workstream.

Detailed report: [Cross-tenant confirmatory rerun](cross-tenant-confirmatory-rerun-2026-12-16.md). Manuscript addendum: [T0 cache-key partition differential](manuscript-methodology-results-draft.md#addendum--t0-cache-key-partition-differential-2026-12-16).


---

## Nginx tenant-keyed mitigation confirmation — 2026-12-16

The additive Nginx tenant-keyed control has now been runtime-validated. Workflow [#49866770050](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49866770050) completed successfully on source revision `09872a3152566fe9fe3bd99208b1bc99ebe38c0f`. Job `153665952192` passed runner tests, deterministic-oracle tests, all pilot scenarios, both confirmatory conditions and artifact upload.

- Artifact ID `17031808481`; SHA-256 `5bdaafa6bc157e3fd190ec8431858277ae7901ce3bca2f4602bc48ce30cef12c`.
- Nginx 1.30.8 image digest: `sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3`.
- Treatment: add `$http_x_remnant_context_tenant` to the explicit Nginx `proxy_cache_key`; the paired no-Vary scenario does not use response `Vary` to partition tenants.
- No-Vary: cross-tenant follower `correct_partition` 100/100; same-tenant follower `correct_reuse` 100/100.
- Vary control: cross-tenant follower `correct_partition` 100/100; same-tenant follower `correct_reuse` 100/100.
- Each condition has 300/300 valid recipient rows, including 100 inconclusive leader rows. No invalid, unauthorized-reuse, representation-mismatch, incomplete-response or timeout rows occurred in either confirmatory condition.
- The five-trial pilot matrix passed 13 scenarios with 155/155 valid recipient rows. The intentional E07 no-permission and E08 omitted-plan-key negative/control outcomes remain visible.

This is a configuration-specific mitigation counterpart to the baseline Nginx URI-only key, which produced 100/100 unauthorized-reuse classifications for the no-Vary cross-tenant follower. The paired configuration evidence supports that explicit tenant cache-key partitioning eliminated the observed wrong-tenant response in this test setup. It does not establish universal proxy authorization or correctness for other request dimensions. The E08 plan-key mismatch remains an explicit boundary: adding tenant to the key does not partition every response-affecting attribute.

Detailed report: [Nginx tenant-keyed confirmatory result](nginx-tenant-keyed-confirmatory-2026-12-16.md). Manuscript update: [Methodology and results draft](manuscript-methodology-results-draft.md).


---

## Nginx tenant-and-plan-keyed confirmation — 2026-12-16

Pilot Campaign [#353](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49875052924) completed successfully on source revision `a781c80fb2ac1b5d993a59170b50403514d618f4`; job `153695298367` passed. Artifact ID `17037935956`, SHA-256 `76e6abd647c0fdb9d1afe66a3e42beca84d3744b9f58337ba4f7291b0e3e4e21`.

- The tenant+plan cache-key treatment completed all 13 pilot scenarios with 155/155 complete recipient rows.
- Aggregate outcomes: 50 correct reuse, 25 correct fallback, 5 correct partition, 5 unauthorized reuse, and 70 inconclusive. The five unauthorized-reuse rows are the deliberately ineligible E07 negative condition.
- In E08, the premium-plan follower was classified as correct fallback in 5/5 trials, while the same-plan follower remained correct reuse in 5/5. Baseline URI-only and tenant-only treatments had five representation mismatches for the premium-plan follower.
- Mixed-tenant control: 5/5 cross-tenant correct partitions and 5/5 same-tenant correct reuse; leader rows remain inconclusive.
- Plan-Vary control: 5 correct fallbacks and 10 inconclusive rows; no representation mismatch was classified, but this is not evidence of direct follower attachment.

The paired E08 result supports that a plan dimension was needed in addition to tenant for this synthetic response-dependent scenario. The result is configuration-specific, and the synthetic context headers do not establish a trusted identity-injection boundary. Origin correlation is not direct proof of internal attachment. No universal Nginx or product-wide security claim is made.

Detailed report: [Nginx tenant-and-plan-keyed confirmatory result](nginx-tenant-plan-keyed-confirmatory-2026-12-16.md). Manuscript update: [Methodology and results draft](manuscript-methodology-results-draft.md).
