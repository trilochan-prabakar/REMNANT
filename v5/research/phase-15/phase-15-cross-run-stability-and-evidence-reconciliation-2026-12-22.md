# Phase 15 — PR-triggered campaign rerun and cross-run evidence audit

**Status:** Completed — latest PR-triggered workflow set and four Varnish T2 campaign artifacts reconciled  
**Date:** 2026-12-22  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**Source revision:** `ba1827c27253d7a17467a982f570c7e6bb9ca3b2`  
**PR:** [#18](https://github.com/trilochan-prabakar/REMNANT/pull/18) (must remain open, draft and unmerged)

## 1. Scope and workflow status

The latest commit triggered 18 GitHub Actions workflow runs on the PR branch. All 18 reached `completed/success`; no run remained active at audit time. This establishes CI/workflow success for this revision. It does not mean every scheduled experiment produced a valid trial report.

This audit inspected the downloaded artifacts for the latest Phase 11, 12, 13 and 14 campaigns and the Trickster ProgressiveCollapseForwarder (PCF) instrumentation campaign. The four Varnish T2 campaigns each scheduled 120 attempts. Every attempt remains in its campaign denominator, including incomplete attempts.

| Workflow | Run ID | Artifact ID | Scheduled | Valid reports | Incomplete |
|---|---:|---:|---:|---:|---:|
| Phase 11 — follower-count / eligibility | 51091107810 | 17561941364 | 120 | 86 | 34 |
| Phase 12 — fixed-order leader barrier | 51091107817 | 17560652948 | 120 | 82 | 38 |
| Phase 13 — balanced-order replication | 51091107650 | 17562240350 | 120 | 106 | 14 |
| Phase 14 — synchronized TCP trace | 51091107808 | 17561109319 | 120 | 81 | 39 |
| **Total across distinct campaigns** |  |  | **480** | **355** | **125** |

The totals are a workload/evidence inventory only. They must not be pooled as 480 exchangeable independent trials: the campaigns test different conditions, and repeated runs of the same design are separate executions.

## 2. Phase 11 — latest confirmatory follower matrix

The 30-attempt-per-cell artifact reconciles as follows:

| Cohort | Valid reports | Incomplete | Valid recipient rows | Follower outcomes |
|---|---:|---:|---:|---|
| Mixed same- and cross-tenant followers | 22 | 8 | 66 | 22 `correct_reuse`; 22 `unauthorized_reuse`; 22 leader-baseline `inconclusive` |
| Cross-tenant only | 23 | 7 | 46 | 23 `unauthorized_reuse`; 23 leader-baseline `inconclusive` |
| No followers | 20 | 10 | 20 | 20 leader-baseline `inconclusive` |
| Same-tenant only | 21 | 9 | 42 | 21 `correct_reuse`; 21 leader-baseline `inconclusive` |
| **Total** | **86** | **34** | **174** | **43 correct same-tenant reuse; 45 unauthorized cross-tenant reuse; 86 leader-baseline inconclusive rows** |

The follower classifications are consistent across the completed reports: same-tenant followers are correctly reused, while cross-tenant followers receive unauthorized reuse in the tested unpartitioned VCL. The leader rows are expected baseline/inconclusive rows, not additional follower failures. Incomplete attempts remain excluded from outcome counts but retained in the scheduled denominator.

Attachment remains inferred from response/origin correlation (grade C); this is not direct Varnish waiter-registration evidence.

## 3. Phase 12 — latest fixed-order leader-barrier campaign

| First chunk | Valid reports | Incomplete / barrier timeouts |
|---|---:|---:|
| 8 KiB | 13/30 | 17 |
| 16 KiB | 18/30 | 12 |
| 24 KiB | 21/30 | 9 |
| 32 KiB | 30/30 | 0 |
| **Total** | **82/120** | **38** |

This is another fixed 8→16→24→32 KiB execution-order campaign. It remains descriptive and cannot isolate chunk-size effects from position, elapsed time or warm-up. It is not a substitute for the balanced-order Phase 13 design.

## 4. Phase 13 — latest balanced-order replication

The artifact verifies 30 four-record blocks and zero order-integrity errors. Each size occupied each of the four positions seven or eight times.

| First chunk | Valid reports | Incomplete / barrier timeouts |
|---|---:|---:|
| 8 KiB | 21/30 | 9 |
| 16 KiB | 29/30 | 1 |
| 24 KiB | 26/30 | 4 |
| 32 KiB | 30/30 | 0 |
| **Total** | **106/120** | **14** |

The balanced schedule removes the fixed-position confound, but the outcome sequence is not monotonic across 8, 16 and 24 KiB. This run supports only a fixture-bounded association between the configured chunk variant and barrier completion. It does not establish a universal size threshold or internal Varnish mechanism.

## 5. Phase 14 — latest TCP metadata campaign

The latest PR-triggered run completed all 120 scheduled attempts and produced packet metadata:

- 11,923 packet metadata rows; no reconciliation integrity errors.
- Clock alignment: 120 samples; minimum 0.774 ms, median 1.097 ms, maximum 2.682 ms.
- No raw PCAP retained in the artifact.
- Nonzero TCP segment-payload observations were present on the monitored backend and client-facing tuples in all 30/30 attempts in each chunk-size cell. The retained metadata does not decode HTTP response-body bytes.
- Valid runner reports: 8 KiB 10/30, 16 KiB 20/30, 24 KiB 21/30, 32 KiB 30/30; 39 attempts were incomplete/barrier timeouts.
- Origin first-chunk flush events were recorded in all 30 attempts per size.

The capture establishes packet observations on both monitored paths during every attempt, including attempts whose runner-level first-chunk barrier did not complete. It does not prove that the client application consumed the payload, nor does it identify Varnish's internal buffering, fetch or waiter state. Capture-interface packet/segment observations are not unique wire-packet counts. The `runner_body_bytes_observed` field is event-derived and must not be described as literal byte volume.

## 6. Trickster PCF instrumentation — direct registration evidence

The instrumentation artifact reports:

- Six PCF candidate evaluations; five sessions created and one not created.
- Fifteen direct PCF client-registration events in total.
- Five T2 trials; two followers registered in each trial.
- All ten follower registrations occurred before the corresponding origin gate release.
- Instrumented and uninstrumented functional outcomes were equivalent in this five-repetition comparison: ten `correct_reuse` follower rows and five leader-baseline `inconclusive` rows in each arm.
- The descriptive latency comparison is sequential and not randomized/paired; it does not support a causal instrumentation-overhead claim.

This is direct evidence that the named followers registered at the `ProgressiveCollapseForwarder.AddClient` call site in the instrumented Trickster build. It does not establish that every registered follower completed the full stream successfully, and it does not transfer to Varnish or other proxy implementations.

## 7. Cross-run stability finding

The latest artifacts differ from earlier successful executions already documented in Phases 11–14:

- Phase 11's latest 86/120 valid reports match the previously recorded corrected PR rerun, while earlier executions produced 61/120 and 76/120.
- Phase 12's latest 82/120 is distinct from the earlier 99/120 and 83/120 executions.
- Phase 13's latest 106/120 differs from the previously audited 103/120 execution.
- Phase 14's latest 81/120 differs materially from the earlier successful run #25 result of 105/120.

These differences are not CI failures: the workflows and reconciliation gates passed. They are experimental run-to-run variability and must be represented in the research record. Do not silently replace earlier results with the latest run, pool recipient rows as independent samples, or describe a green workflow as 120/120 valid trials.

The latest artifacts' ZIP SHA-256 digests are:

| Artifact ID | SHA-256 |
|---:|---|
| 17561941364 | `24bedff3bed6d3427b420b65e6130d312b890e3a70e6578fd5c5df5a2679fe8a` |
| 17560652948 | `2b5d280e6364985f117a675fe8a87c02af1ed201b0390ba88caa9b45fbc0e653` |
| 17562240350 | `98161e8260ae4b3e0295419d6591e19b7cd2435701aaa4fbc1e64444b744e366` |
| 17561109319 | `c50d4b1922635f7f19d2e8d737b0cdf296cfbb4f18fe4e7a7d23e4c0ae35b3b5` |
| 17562370996 | `294eafd0f25ed81245249283ae9d5a2e7a835516f7921ea4d812116d4a7a21af` |

## 8. Disposition and next research action

Phase 15's evidence reconciliation is complete. The next technical work should not simply add more repetitions. It should investigate why client-visible barrier completion varies across otherwise frozen runs and reconcile, per attempt, the runner event timeline with origin flush events and backend/client TCP observations. The analysis must retain separate clock domains, use UTC alignment only where measured, and avoid inferring internal proxy state from packet presence alone.

The remaining research matrix gaps also remain open: the full E01–E10 × proxy × phase matrix is not complete; selected NGINX and standard Trickster E10 schedules remain observationally unsupported. Decide which unsupported cells materially affect the paper's central claims before launching more broad campaigns.

The Phase 10 manuscript remains an internal-review draft. Independent second-operator reproduction, independent technical review, final authorship/venue decisions and submission approval remain outstanding. PR #18 remains open, draft and unmerged.
