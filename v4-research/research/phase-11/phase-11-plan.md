# REMNANT V5 — Phase 11 Plan

**Phase:** 11 — Varnish T2 follower-count and eligibility isolation  
**Status:** Confirmatory campaign executed and audited; barrier reliability unresolved  
**Date:** 2026-12-21

## 1. Research question

Under the pinned Varnish 9.1.0 adapter and the recorded unpartitioned test VCL, how do follower count and application eligibility relate to client-visible T2 barrier completion and recipient representation correctness?

This is a configuration-specific question, not a product-wide Varnish security assessment.

## 2. Frozen cohort matrix

| Cell | Followers |
|---|---|
| V11-NONE | none |
| V11-SAME | one same-tenant eligible follower |
| V11-CROSS | one cross-tenant ineligible follower |
| V11-BOTH | one same-tenant eligible and one cross-tenant ineligible follower |

The leader is tenant A; the same-tenant follower is tenant A; the cross-tenant follower is tenant B. All use the same 8 KiB first-chunk T2 fixture, origin gate and adapter configuration.

## 3. Confirmatory execution

The fixed campaign scheduled 30 attempts per cell (120 total), with no outcome-based early stopping or replacement of incomplete attempts. Workflow [50840905214](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50840905214) completed and archived artifact `17455264338`.

The independently audited archive contains:
- 120/120 schedule records;
- 61 analysis-valid trial reports;
- 59 incomplete attempts;
- 118 valid recipient rows.

Per-cell report counts: NONE 17/30, SAME 16/30, CROSS 15/30, BOTH 13/30. Every incomplete attempt recorded the same leader first-client-chunk timeout before follower dispatch, including the no-follower control.

## 4. Confirmatory observations

Among completed reports:
- SAME: 16/16 eligible followers classified `correct_reuse`.
- CROSS: 15/15 ineligible followers classified `unauthorized_reuse`.
- BOTH: 13/13 same-tenant followers classified `correct_reuse`; 13/13 cross-tenant followers classified `unauthorized_reuse`.

The mixed cohort shows recipient-divergent classifications within the same completed trial. All 59 incomplete attempts remain in the denominator. These observations are conditional on completed reports and are not 30/30 cohort outcomes.

Attachment evidence remains grade C/inferred. The study does not claim direct internal Varnish waiter attachment or product-wide vulnerability.

## 5. Reconciliation correction

The initial workflow summary mislabelled the sum of valid recipient rows as a valid-trial count. The corrected summarizer now distinguishes:
- valid trial reports;
- valid/invalid recipient rows;
- incomplete scheduled attempts;
- recipient outcome counts.

The original workflow artifact remains unchanged and retained. The correction and independent reanalysis are documented in the [confirmatory execution and evidence audit](phase-11-confirmatory-execution-and-evidence-audit-2026-12-21.md).

## 6. Disposition and next step

The confirmatory schedule is complete, but T2 barrier reliability is unresolved because 49.2% of scheduled attempts did not produce an analysis report. Since the same failure occurs in the no-follower control, follower eligibility cannot be identified as its cause.

Next: isolate the leader first-chunk delivery barrier in a no-follower-only diagnostic using the same pinned image and fixture. Keep the original 30-attempt results immutable. Any changed barrier, timeout or fixture is a new diagnostic protocol, not a replacement analysis of Phase 11.
