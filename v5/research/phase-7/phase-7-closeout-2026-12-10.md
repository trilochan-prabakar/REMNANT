# REMNANT V5 — Phase 7 Closeout and Evidence Audit

**Date:** 2026-12-10  
**Source revision:** `43ad43857ea6b64ae530bb4a7c135d4fa5dae08b`  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**PR:** [#18 — open, draft, unmerged](https://github.com/trilochan-prabakar/REMNANT/pull/18)

## Executive disposition

**Phase 7 engineering, bounded cross-proxy pilot, Varnish T1 confirmatory/mitigation experiment, instrumentation equivalence control, evidence audit and research closeout are complete for the executed scope.** This is not a claim that every planned proxy/phase cell executed successfully. Varnish T2 and other observational-timeout cells remain explicitly unvalidated; the Varnish T2 root cause remains unresolved.

The campaign establishes a recipient-level comparison for supported E10 T1/T2 cells across Varnish 9.1.0, Apache Traffic Server 10.2.1 and Trickster Progressive 2.2.0. It also preserves the evidence boundary between client-visible response behavior and internal follower registration.

## 1. Work-package disposition

| Work package | Disposition | Evidence / limitation |
|---|---|---|
| P7.1 Scope and baseline freeze | Complete | Frozen Phase 5/6 baseline, hypotheses, gates and non-goals retained in the Phase 7 plan. |
| P7.2 E10 scenario/control suite | Complete | Existing mixed E10 T1/T2 retained; additive all-ineligible T1/T2 controls; recipient-specific chunks; oracle representation gate; regression tests. |
| P7.3 Varnish T2 diagnosis | Complete with unresolved root cause | Historical homogeneous T2 failure not reproduced in the retained Phase 6 schedule; Phase 7 mixed/all-ineligible E10 T2 again failed the client first-chunk barrier in partial trials. No complete analysis report; no root cause asserted. |
| P7.4 Native attachment feasibility | Complete for bounded positive control | Trickster PCF AddClient registration directly observed. A five-trial homogeneous T2 instrumented/uninstrumented comparison had identical oracle outcomes; latency deltas are descriptive only. No CPU/memory or randomized paired benchmark; Varnish/ATS attachment evidence remains indirect. |
| P7.5 Cross-proxy E10 execution | Complete for bounded pilot plus Varnish T1 confirmation | Eight valid five-trial E10 pilot cells plus four 100-trial Varnish T1 baseline/mitigation cells. Varnish T2 invalid; NGINX and selected Trickster schedules observationally timed out. |
| P7.6 Statistical/comparative analysis | Complete for executed scope | Five-repetition cross-proxy pilot cells plus 100-repetition Varnish T1 confirmatory cells; trial is the independent unit and Wilson intervals are reported below. No confirmatory claim is made for unresolved T2 cells. |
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
4. Varnish E10 T2 did not produce a valid Phase 7 analysis report. Its partial logs show a client-visible first-chunk barrier timeout. The root cause remains unresolved.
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
- Varnish T2 partial failures and timeout-classified cells remain unresolved and must be retained in any paper.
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

**Phase 7 closeout is complete for the executed bounded scope: cross-proxy E10 pilot, Varnish T1 100-trial baseline/mitigation confirmation, and a homogeneous Trickster T2 instrumentation-equivalence control.** The project has audited recipient-level outcomes, explicit invalid/timeout accounting, configuration-specific mitigation evidence, a native Trickster registration diagnostic and a paper-ready closeout. Varnish T2 and other observational-timeout cells remain unvalidated; the broader T2 confirmatory matrix is still open.

PR #18 remains open, draft and unmerged. No merge to the base branch is performed.
