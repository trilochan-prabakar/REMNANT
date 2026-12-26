# REMNANT V5 — Phase 11 Pilot Execution and Evidence Audit

**Date:** 2026-12-21  
**Phase:** 11 — Varnish T2 follower-count and eligibility isolation  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**Workflow:** [Run 50821085358](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50821085358)  
**Source revision:** `d5b4fc847427b1962ad3b01924a4d1eab5309a31`  
**Artifact ID:** `17446647038`  
**Artifact size:** 1,137,409 bytes  
**Artifact SHA-256:** `b25a7495d6ed4319445fd737ec5362aea032d2bed39aed15119dc35eb305e3a7`

## 1. Scope

This audit covers the existing Phase 7 Varnish T2 follower-matrix step, now adopted as the Phase 11 pilot baseline. The four controlled cohorts isolate follower count and application eligibility while holding the Varnish 9.1.0 adapter, 8 KiB first-chunk fixture, origin gate and T2 client-observable barrier constant:

1. No followers.
2. One same-tenant eligible follower.
3. One cross-tenant ineligible follower.
4. One same-tenant eligible and one cross-tenant ineligible follower.

The workflow ran five independent attempts per cohort. Each scenario declared one repetition per attempt. The audit treats a complete deterministic report as a valid trial; a workflow job's overall success is not treated as proof that every cell completed.

## 2. Artifact inspection

The downloaded ZIP was inspected directly. Its SHA-256 matched the GitHub artifact digest above. The follower-matrix subtree contained per-attempt scenario snapshots, provenance, schedule-execution records, runner/origin JSONL and deterministic analysis reports where available.

The matrix produced **14 valid trial reports out of 20 scheduled attempts**. Six attempts exited before producing a deterministic analysis report and remain invalid/incomplete rather than being reclassified as correctness failures.

| Cohort | Valid reports | Scheduled attempts | Valid recipient rows | Observed recipient outcomes |
|---|---:|---:|---:|---|
| No followers | 4 | 5 | 4 | 4 leader rows inconclusive by design |
| Same-tenant only | 4 | 5 | 8 | 4 correct-reuse followers; 4 leader rows inconclusive |
| Cross-tenant only | 3 | 5 | 6 | 3 unauthorized-reuse followers; 3 leader rows inconclusive |
| Both followers | 3 | 5 | 9 | 3 correct-reuse same-tenant followers; 3 unauthorized-reuse cross-tenant followers; 3 leader rows inconclusive |
| **Total** | **14** | **20** | **27** | **7 correct-reuse, 6 unauthorized-reuse, 14 inconclusive** |

The 14 inconclusive rows are leader/source rows. They are not follower failures. Each valid follower row matched the expected body digest for the observed outcome classification.

## 3. Main observations

### 3.1 Delivery-barrier validity is not uniform

The leader crossed the client-visible first-chunk barrier in:
- no-follower: 4/5 attempts;
- same-tenant-only: 4/5;
- cross-tenant-only: 3/5;
- both-followers: 3/5.

This is evidence of an intermittent barrier/completion problem in the tested full Varnish harness. The six incomplete attempts must remain visible. The successful attempts do not establish that the failure mechanism is fixed.

### 3.2 Recipient eligibility remains decisive when a report is valid

Across the valid follower rows:
- all seven same-tenant eligible followers were classified `correct_reuse`;
- all six cross-tenant ineligible followers were classified `unauthorized_reuse`.

The both-followers cohort is especially informative: the same trial reports contain one eligible follower classified `correct_reuse` and one ineligible follower classified `unauthorized_reuse`. This demonstrates recipient-divergent outcomes under the same declared T2 cohort in the tested VCL and schedule.

### 3.3 Evidence boundary

The oracle marks the response-sharing/attachment evidence as grade C (inferred), based on shared origin-request correlation. This does **not** prove native Varnish waiter attachment or direct internal follower registration. The findings concern recipient-visible classifications and body correctness under the recorded schedule.

## 4. Interpretation

The pilot supports two separate conclusions for the pinned Varnish 9.1.0 adapter and tested configuration:

1. T2 barrier completion is intermittent across all four follower-count/eligibility cohorts.
2. In completed reports, the tested unpartitioned configuration reused the leader's tenant-A representation for cross-tenant followers, while same-tenant followers received the expected tenant-A representation.

The pilot does not establish a Varnish product-wide vulnerability, a universal T2 behavior, an exact root cause for the intermittent delivery gap, or direct internal waiter attachment. The results do not justify treating backend-close or other diagnostic settings as mitigations.

## 5. Phase 11 pilot disposition

**Pilot status: complete and audited. Confirmatory status: not yet complete.**

The existing 5-attempt-per-cell pilot is not a confirmatory sample. Phase 11 proceeds to a separately frozen 30-attempt-per-cell confirmatory protocol. The follow-up must preserve invalid/incomplete attempts, report validity separately from correctness, retain the exact image/config/scenario hashes, and avoid outcome-based early stopping.

## 6. Reproduction

1. Check out source revision `d5b4fc847427b1962ad3b01924a4d1eab5309a31`.
2. Use the Varnish image pinned by `v5/adapters/varnish/compose.yaml` and record the resolved platform digest.
3. Run the Phase 7 cross-proxy workflow's step **Isolate Varnish T2 follower-count and eligibility effects**.
4. Preserve all five attempt directories, including attempts without analysis reports.
5. Recompute the ZIP SHA-256 and compare with the artifact digest above before interpreting the extracted evidence.

A rerun on a later source revision is a new evidence tranche and must not overwrite this artifact or be presented as an exact reproduction of the archived run.
