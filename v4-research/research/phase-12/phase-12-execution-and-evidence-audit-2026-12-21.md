# Phase 12 — Varnish T2 Leader First-Chunk Barrier Execution and Evidence Audit

**Status:** First 120-attempt diagnostic campaign completed and independently reconciled  
**Date:** 2026-12-21  
**Workflow run:** [50844269803](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50844269803)  
**Artifact:** `remnant-v5-phase12-varnish-t2-barrier-sweep` (artifact ID `17457406657`)  
**Artifact SHA-256:** `697affa0c5080882a30a43d2a0b55f18ddbda9dd9f6b2a314d7032127f0ebe33`

## 1. Research question and controlled factors

The campaign tested whether the origin's first body-chunk payload size was associated with completion of the leader's client-visible T2 first-chunk barrier in the pinned Varnish Cache 9.1.0 setup.

All cells had no followers. The same leader identity, later body chunks and release gates, Varnish image digest, Compose topology, VCL and runner timeouts were retained. Only the first tenant-A body variant length changed. Each size had 30 scheduled attempts. No outcome-based stopping or replacement was performed.

## 2. Execution reconciliation

The downloaded ZIP's SHA-256 matched GitHub's artifact digest. The archive contained exactly 30 attempt directories for each of the four scenario IDs. Every attempt had a schedule-execution record.

| First chunk | Scheduled | Valid analysis reports | Incomplete | Barrier timeout / late first chunk |
|---|---:|---:|---:|---:|
| 8 KiB | 30 | 22 | 8 | 8 |
| 16 KiB | 30 | 20 | 10 | 10 |
| 24 KiB | 30 | 27 | 3 | 3 |
| 32 KiB | 30 | 30 | 0 | 0 |
| **Total** | **120** | **99** | **21** | **21** |

All 21 incomplete attempts recorded the first client-visible chunk after the five-second barrier had timed out; the late chunk did not retroactively pass the barrier. All 99 completed attempts recorded the expected sequence: leader first chunk observed, T2 client first-chunk barrier observed, response completion and trial finish. No follower was present in any cell.

## 3. First-chunk observation latency

The workflow summary reports runner-monotonic client-observation latency:

| First chunk | n | Minimum (ms) | Median (ms) | Maximum (ms) |
|---|---:|---:|---:|---:|
| 8 KiB | 30 | 4.921 | 5.463 | 5,068.405 |
| 16 KiB | 30 | 5.197 | 5.887 | 5,071.902 |
| 24 KiB | 30 | 5.449 | 6.121 | 5,078.198 |
| 32 KiB | 30 | 5.930 | 6.522 | 7.881 |

The maxima for the first three cells include late observations after the five-second barrier timeout. These are not successful barrier latencies. The median values are below the timeout, but the timeout tail and incomplete reports must remain visible.

## 4. Interpretation

Within this pinned no-follower setup, first-chunk size was associated with a material change in observed barrier completion: 32 KiB completed 30/30, compared with 22/30 at 8 KiB, 20/30 at 16 KiB and 27/30 at 24 KiB. The sequence is not strictly monotonic across 8, 16 and 24 KiB. More importantly, the workflow invoked all four scenarios in the same fixed order (8, 16, 24, 32 KiB) within every attempt block. Chunk size is therefore confounded with execution position, elapsed campaign time and possible warm-up/state effects. The observed difference cannot be attributed to chunk size from this campaign alone. The 32 KiB 30/30 result is descriptive and requires balanced-order replication.

Because no followers were present, the campaign isolates the leader's client-visible barrier from follower-count and tenant-eligibility effects. However, fixed scenario order prevents a clean chunk-size causal comparison. Runner timestamps describe client observation only. They do not reveal Varnish's internal buffering, fetch scheduling, waiter state or attachment semantics.

## 5. Phase 11 repeat-run reconciliation

The corrected Phase 11 summarizer was executed in two additional workflow runs after the earlier 61-report execution. Both completed successfully and preserved all 120 scheduled attempts:

| Execution | Valid reports | Incomplete | Valid recipient rows |
|---|---:|---:|---:|
| Original audited execution | 61 | 59 | 118 |
| Corrected push rerun, run 50843666435 | 76 | 44 | 147 |
| Corrected pull-request rerun, run 50843680249 | 86 | 34 | 168 |

Across both corrected reruns, 77 completed same-tenant follower rows were classified `correct_reuse`, and 76 completed cross-tenant follower rows were classified `unauthorized_reuse`. Per-run valid report counts varied, showing that barrier completion is not stable across executions even with the frozen scenario matrix. These executions are retained as separate runs, not pooled as independent trials.

Exact corrected-run outcome counts:
- Push rerun: same-only 20 `correct_reuse`; mixed 14 `correct_reuse` and 14 `unauthorized_reuse`.
- Pull-request rerun: same-only 21 `correct_reuse`; mixed 22 `correct_reuse` and 22 `unauthorized_reuse`.
- Cross-only: 23 and 17 `unauthorized_reuse`, respectively.
- No-follower: no follower outcome rows, as expected.

This confirms the conditional follower classification in the completed reports while leaving direct native Varnish waiter attachment unproven (grade C/inferred).

## 6. Evidence integrity and limitations

- Raw workflow artifact retained unchanged; artifact digest recorded above.
- Every scheduled attempt was counted, including incomplete attempts.
- A report is a trial-level record; recipient rows are not independent trials.
- No production identity, customer data or real credentials were used.
- Results apply only to the pinned Varnish image, VCL, fixture and runner configuration.
- No claim is made about other Varnish versions, configurations or proxy products.
- No internal buffering or waiter-attachment cause is established.

## 7. Disposition and next diagnostic

Phase 12's first campaign is complete as a descriptive diagnostic, but its chunk-size interpretation is confounded by fixed execution order. The next experiment must use a balanced four-position order (Latin-square rotation) so every size occupies each execution position seven or eight times across 30 blocks. Preserve the same pinned image, VCL, topology, timeout settings and no-follower design. Only after balanced-order replication should a targeted, time-correlated transport/origin trace be used to test a candidate streaming/fetch mechanism. Do not infer internal waiter attachment from shared origin events.

The Phase 11 and Phase 12 raw artifacts remain separate, immutable execution records.
