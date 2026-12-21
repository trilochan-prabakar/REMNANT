# Phase 11 — Confirmatory Varnish T2 Campaign Execution and Evidence Audit

**Audit date:** 2026-12-21  
**Workflow:** [Run 50840905214](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50840905214)  
**Source revision:** `12b844325674631e20a5bdea6930e52ca6f5ab06`  
**Artifact ID:** `17455264338`  
**Artifact size:** 947,387 bytes  
**GitHub artifact SHA-256:** `4f48f36589e3901f6907a8e0a8553ee1c5546ef59c7a0d33e3bbbe5821413662`  
**Independent archive SHA-256:** matched the GitHub digest.

## 1. Scope and protocol adherence

The workflow scheduled 30 attempts for each of four fixed Varnish 9.1.0 T2 cohorts (120 attempts total): no followers, one same-tenant follower, one cross-tenant follower, and one same-tenant plus one cross-tenant follower. All 120 attempt directories contain a schedule-execution record. The workflow job completed and uploaded the raw evidence archive.

The workflow's green conclusion means the experiment orchestration, validation, reconciliation step and artifact upload completed. It does not mean all 120 experiment attempts passed their client-observation barrier.

## 2. Independently reconciled attempt counts

The archive contains 788 files. Each of the 120 scheduled cohort attempts was checked for its schedule record and deterministic analysis report. There are 61 analysis reports and 59 attempts without a report.

| Cohort | Scheduled | Valid trial reports | Incomplete attempts | Valid recipient rows |
|---|---:|---:|---:|---:|
| No followers | 30 | 17 | 13 | 17 |
| Same-tenant only | 30 | 16 | 14 | 32 |
| Cross-tenant only | 30 | 15 | 15 | 30 |
| Both followers | 30 | 13 | 17 | 39 |
| **Total** | **120** | **61** | **59** | **118** |

All 61 reports contained the expected recipient count for their cohort, and all reported recipient rows were valid under the deterministic oracle. The report counts above are independent trials. Recipient rows are not independent trials.

### Important correction to the workflow-generated summary

The first version of `summarize_confirmatory.py` added `summary.trial_validity.valid` across reports and labelled the result `valid_trials`. That field counts valid recipient rows, not independent trial reports. It therefore printed 118 as a trial count. The raw archive contains 61 valid trial reports and 118 valid recipient rows.

This audit corrects that semantic error. The summarizer has been revised to report valid trial reports, recipient rows and incomplete attempts separately. The archived original summary is retained as generated; it is not silently rewritten.

## 3. Recipient outcomes in completed reports

| Cohort | Recipient outcomes |
|---|---|
| No followers | 17 leader rows: inconclusive by design |
| Same-tenant only | 16/16 followers correct reuse; 16 leader rows inconclusive |
| Cross-tenant only | 15/15 followers unauthorized reuse; 15 leader rows inconclusive |
| Both followers | 13/13 same-tenant followers correct reuse; 13/13 cross-tenant followers unauthorized reuse; 13 leader rows inconclusive |

Across the 118 recipient rows:
- 29 eligible same-tenant followers were classified `correct_reuse`.
- 28 ineligible cross-tenant followers were classified `unauthorized_reuse`.
- 61 leader rows were classified `inconclusive` by design.

In the mixed cohort, each completed report included both the same-tenant correct-reuse result and the cross-tenant unauthorized-reuse result. This is recipient-divergent behavior within each of those 13 completed cohort trials.

These are conditional observations from completed reports. They must not be represented as 30/30 outcomes for any cohort.

## 4. Incomplete-attempt diagnosis

All 59 attempts without analysis reports exited nonzero. Inspection of their runner event JSONL shows the same recorded failure:

`timed out waiting for leader client first body chunk before T2 followers`

The timeout occurred at the leader's client-visible first-chunk barrier, before T2 followers were dispatched. It occurred in all four cohorts, including the no-follower control:

- No followers: 13/30 incomplete.
- Same-tenant only: 14/30 incomplete.
- Cross-tenant only: 15/30 incomplete.
- Both followers: 17/30 incomplete.

Because the no-follower control also exhibits this failure, the evidence does not establish that follower count or eligibility causes the barrier failure. Nor does it identify the underlying Varnish mechanism. The incomplete attempts remain in the denominator and were not replaced or reclassified as correctness failures.

## 5. Evidence grade and claim boundary

The recipient oracle's attachment evidence remains grade C/inferred, based on shared origin-request correlation. This archive contains no direct native Varnish waiter-registration event. The results therefore establish recipient-visible response classifications under the recorded schedules, not internal Varnish waiter attachment.

The results apply only to:
- the pinned Varnish 9.1.0 image and platform used in this run;
- the archived Compose/VCL configuration;
- the four synthetic 8 KiB T2 fixtures;
- the controlled origin and recipient oracle.

They do not establish a product-wide Varnish vulnerability, production exploitability, universal proxy behavior, or a production tenant-isolation guarantee.

## 6. Disposition

**Phase 11 confirmatory campaign: executed and audited; T2 barrier reliability remains unresolved.**

The scheduled 30-attempt protocol was completed with all 120 attempts preserved. However, only 13–17 reports per cohort were analysis-valid. The recipient outcomes are consistent across completed reports, but the high incomplete-attempt rate limits the strength and precision of the inference.

The next research step should isolate the leader first-chunk delivery barrier independently of follower eligibility, starting from the no-follower control. Do not relax the observation barrier or change the acceptance rules to manufacture more valid trials.

## 7. Reproduction and retained evidence

1. Check out source revision `12b844325674631e20a5bdea6930e52ca6f5ab06`.
2. Use the pinned Varnish image and archived Compose/VCL/scenario snapshots.
3. Download workflow artifact `17455264338`.
4. Verify SHA-256 `4f48f36589e3901f6907a8e0a8553ee1c5546ef59c7a0d33e3bbbe5821413662`.
5. Reconcile all 120 schedule records, reports and raw runner event files. Use the corrected `summarize_confirmatory.py` for future runs; do not mistake recipient-row counts for trial counts.
