# REMNANT V5 — Phase 7 Closeout and Evidence Audit

**Date:** 2026-12-10  
**Source revision:** `02cb6928966fa4f2e17ae3926e1f51cd3eabd5a8`  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**PR:** [#18 — open, draft, unmerged](https://github.com/trilochan-prabakar/REMNANT/pull/18)

## Executive disposition

**Phase 7 engineering, control-suite, cross-proxy execution, evidence audit and research closeout are complete for the bounded campaign described here.** This is not a claim that every planned proxy/phase cell executed successfully. Invalid and observational-timeout cells remain explicitly unvalidated, and the original Varnish T2 root cause remains unresolved.

The campaign establishes a recipient-level comparison for supported E10 T1/T2 cells across Varnish 9.1.0, Apache Traffic Server 10.2.1 and Trickster Progressive 2.2.0. It also preserves the evidence boundary between client-visible response behavior and internal follower registration.

## 1. Work-package disposition

| Work package | Disposition | Evidence / limitation |
|---|---|---|
| P7.1 Scope and baseline freeze | Complete | Frozen Phase 5/6 baseline, hypotheses, gates and non-goals retained in the Phase 7 plan. |
| P7.2 E10 scenario/control suite | Complete | Existing mixed E10 T1/T2 retained; additive all-ineligible T1/T2 controls; recipient-specific chunks; oracle representation gate; regression tests. |
| P7.3 Varnish T2 diagnosis | Complete with unresolved root cause | Historical homogeneous T2 failure not reproduced in the retained Phase 6 schedule; Phase 7 mixed/all-ineligible E10 T2 again failed the client first-chunk barrier in partial trials. No complete analysis report; no root cause asserted. |
| P7.4 Native attachment feasibility | Complete as feasibility assessment | Trickster PCF AddClient registration directly observed; Varnish VSL and ATS metrics remain indirect. Instrumented/uninstrumented equivalence and overhead controls were not completed, so instrumentation is not used to claim cross-proxy behavior preservation. |
| P7.5 Cross-proxy E10 execution | Complete for bounded supported cells | Eight valid five-trial cells; Varnish T2 invalid; NGINX and selected Trickster schedules observationally timed out. |
| P7.6 Statistical/comparative analysis | Complete at pilot/descriptive level | Trial is the independent unit. Five repetitions per valid cell; descriptive outcomes and Wilson intervals are reported below. No confirmatory claim. |
| P7.7 Registry/evidence audit | Complete | Capability registry updated to reflect Phase 7 observations and unresolved cells; artifacts, run IDs, hashes and claim limits linked here. |
| P7.8 Closeout/paper review | Complete | Paper-ready bounded results, limitations and threat-to-validity review included. |

## 2. Evidence inventory and integrity

### Cross-proxy E10 campaign

- Workflow: [Phase 7 Cross-Proxy E10 Campaign workflow](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48591406469) — success.
- Artifact: `remnant-v5-phase-7-cross-proxy-e10`, ID `16426503998`.
- Artifact SHA-256: `31fd349dfae6cf896c58a1e26978bc8186e61a240c0237b36d066fb658381111`.
- Includes scenario snapshots, recipient results, analysis reports, runner/origin JSONL, provenance manifests, Compose logs and image references.

### Progressive validation / NGINX and Trickster

- Workflow: [Progressive Validation #81](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48591405976) — success.
- Artifact: `remnant-v5-progressive-validation`, ID `16425534966`.
- Artifact SHA-256: `f075c91734bbfa20e346dcffea8fd5f689ed8b52632f92e33803f9beb333f9d0`.
- Several E10 schedules are explicitly marked `observational_schedule_timeout` with zero trials counted. Workflow success means the timeouts were safely classified and artifacts uploaded; it does not mean those cells passed.

### Trickster native PCF registration diagnostic

- Workflow: [Trickster PCF Instrumentation #72](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48591405915) — success.
- Artifact: `remnant-v5-trickster-pcf-instrumented`, ID `16428100189`.
- Artifact SHA-256: `f2a13d8698584af9c6d7a992877b14758786aed848bec7f26cb598df3e123bd5`.
- Five T2 trials; 10 follower registrations observed in `ProgressiveCollapseForwarder.AddClient`; both followers registered before the relevant origin gate release in every trial. Five session-copy-finished events were observed.
- Evidence grade A applies only to direct PCF client-registration events at that call site. It does not prove that every registered follower received a complete, correct stream. Recipient analysis had 10 `correct_reuse` follower rows and five intentionally inconclusive leader rows.

### CI at the source revision

The following source-revision workflows completed successfully: Rust Runner run ID `48591405950`, Phase 6 Research Campaign run ID `48591406124`, Pilot Campaign run ID `48591405955`, Progressive Validation run ID `48591405976`, Trickster PCF Instrumentation run ID `48591405915` and Phase 7 Cross-Proxy E10 run ID `48591406469`. The Phase 7 workflow ran Rust tests, Ruff, Python tests, scenario validation, both proxy campaigns and artifact upload.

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

## 4. Invalid and observationally unsupported cells

### Varnish E10 T2

Both mixed-eligibility and all-ineligible large-first-chunk T2 cells exited nonzero before a complete analysis report was produced.

- Mixed E10 T2: two trials completed before trial 3 aborted while waiting for the leader's client-visible first body chunk; three runner trial files were retained.
- All-ineligible E10 T2: three trials completed before trial 4 aborted at the same declared barrier; four runner trial files were retained.
- The runner emitted `schedule_observation_failed`, `response_incomplete` and `trial_aborted` events with reason `timed out waiting for leader client first body chunk before T2 followers`.
- No recipient rows from either cell are included in the 120 valid-row total. Partial completed-looking trial files are not promoted to a valid campaign report.

This demonstrates a repeatable barrier/observation failure in these Phase 7 Varnish E10 executions, not its underlying root cause. The earlier homogeneous Varnish T2 diagnostic did complete, so the evidence does not justify a blanket claim that Varnish cannot execute T2.

### NGINX and Trickster Basic / standard progressive E10 schedules

The progressive-validation artifact records 12 E10 schedule cells as `observational_schedule_timeout`: four NGINX, four Trickster Basic and four Trickster Progressive standard E10 mixed/all-ineligible T1/T2 cells. Each has zero counted trials. The status reason is failure to observe leader response headers before T1 release, or headers/first chunk before T2 release. These are unvalidated schedule cells, not correctness failures and not proof of product-wide incapability.

The two separate Trickster Progressive large-first-chunk T2 E10 controls did complete and are included in the valid-results table.

## 5. Native attachment evidence

- **Trickster Progressive:** direct `pcf_client_registered` events were emitted at the `AddClient` call site after the active-client count increment. Ten follower registrations were correlated across five homogeneous T2 trials and all occurred before gate release. This is direct registration evidence (grade A for registration only). The separate mixed E10 large-first-chunk T2 run was not instrumented; its recipient outcome must not inherit the PCF registration claim.
- **Varnish:** VSL request/backend transaction observations and client/origin correlation remain grade C for attachment inference; no direct waiter-registration event was established.
- **ATS:** transaction/cache metrics and client/origin correlation remain C/U; no direct follower-registration event was established.

The instrumentation was designed as observational, but no matched instrumented-versus-uninstrumented equivalence/overhead experiment is included in this Phase 7 artifact. Therefore no claim is made that instrumentation has zero behavioral or performance effect.

## 6. Findings bounded to tested configurations

1. Per-recipient outcomes diverged within the same logical mixed cohort. In tested Varnish T1, the same-tenant follower reused correctly while the cross-tenant follower was classified `unauthorized_reuse`; ATS and Trickster Progressive T2 instead separated eligible reuse/fallback from ineligible partitioning.
2. ATS T1/T2 produced independent, representation-correct paths for the ineligible recipients in all four valid cells.
3. Trickster Progressive's large-first-chunk T2 control demonstrated recipient-level reuse/partition divergence, while direct PCF registration evidence remains limited to the separate homogeneous instrumented diagnostic.
4. Varnish E10 T2 did not produce a valid Phase 7 analysis report. Its partial logs show a client-visible first-chunk barrier timeout. The root cause remains unresolved.
5. NGINX and Trickster standard E10 schedules did not reach the declared observation barriers in this run. No unsupported capability conclusion is inferred from timeout alone.
6. No valid Phase 7 cell produced an oracle `representation_mismatch`, `header_mismatch`, `incomplete_response`, `timeout_or_hang` or other invalid recipient outcome. This statement applies only to the 120 valid recipient rows; invalid schedule cells are excluded.

These findings apply only to the pinned builds, adapter configurations, synthetic scenarios, cache-key treatment and declared observation boundaries in the artifacts. They are not universal vulnerability claims or statements about default product configurations.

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

- Five repetitions per valid cell leave wide confidence intervals and do not establish stable population rates.
- Only selected E10 controls and phases were run; the complete E01–E10 matrix was not repeated.
- T1/T2 mean the runner's declared client-visible observation barriers, not identical internal states across proxies.
- Cache-key uniqueness, Vary behavior, Authorization directives, response buffering, header timing and adapter configuration influence comparability.
- Origin request identifiers and client timing do not prove internal follower attachment.
- Direct Trickster AddClient registration does not prove complete downstream delivery.
- Instrumentation equivalence/overhead was not measured.
- Varnish T2 partial failures and timeout-classified cells remain unresolved and must be retained in any paper.
- No AI/ML model is used as a correctness oracle.

## 9. Reproduction

1. Check out source revision `02cb6928966fa4f2e17ae3926e1f51cd3eabd5a8`.
2. Run the Rust runner tests and Python Ruff/pytest checks.
3. Validate the four Phase 7 E10 scenario controls in `.github/workflows/v5-phase-7-cross-proxy.yml`.
4. Run the Phase 7 Cross-Proxy E10 Campaign workflow; preserve artifact ID `16426503998`.
5. Run Progressive Validation; preserve artifact ID `16425534966` including timeout classifications.
6. Run Trickster PCF Instrumentation; preserve artifact ID `16428100189`.
7. Re-run analysis from retained scenario snapshots, recipient results and runner/origin event JSONL. Do not count partial Varnish T2 trials as valid.

## Final status

**Phase 7 closeout is complete for the bounded research campaign.** The project now has audited E10 controls, a stronger recipient representation oracle, valid cross-proxy pilot comparisons, a native Trickster registration diagnostic, explicit invalid/timeout accounting, an updated capability registry and a paper-ready closeout. The open scientific questions are recorded as limitations/future confirmatory work rather than silently treated as completed findings.

PR #18 remains open, draft and unmerged. No merge to the base branch is performed.
