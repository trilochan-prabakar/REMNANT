# Phase 13 — Balanced-Order Varnish T2 Replication Execution and Evidence Audit

**Status:** Completed; order balance verified; bounded association reproduced  
**Date:** 2026-12-21  
**Workflow run:** [50849998088](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50849998088)  
**Artifact:** `remnant-v5-phase13-varnish-t2-balanced-order` (artifact ID `17458423426`)  
**Artifact size:** 1,087,488 bytes  
**Artifact SHA-256:** `6893881cb75eabe48573cad9a74a283090afe7bd547f68f2eab415d8b8d4290a`

## 1. Design and execution integrity

The campaign ran 30 blocks, one no-follower attempt per first-chunk size in each block (120 scheduled attempts). The four-position Latin-square rotation was independently reconciled from archived `execution-order.jsonl` records.

| Size | Position 1 | Position 2 | Position 3 | Position 4 |
|---|---:|---:|---:|---:|
| 8 KiB | 8 | 7 | 7 | 8 |
| 16 KiB | 8 | 8 | 7 | 7 |
| 24 KiB | 7 | 8 | 8 | 7 |
| 32 KiB | 7 | 7 | 8 | 8 |

All 30 blocks had exactly four execution-order records; all expected scenario IDs appeared once per block. The summarizer reported zero order-integrity errors. Each size occupied each position seven or eight times.

## 2. Reconciled outcomes

| First chunk | Scheduled | Valid reports | Incomplete | Barrier timeouts | Late first chunks |
|---|---:|---:|---:|---:|---:|
| 8 KiB | 30 | 21 | 9 | 9 | 8 |
| 16 KiB | 30 | 23 | 7 | 7 | 6 |
| 24 KiB | 30 | 29 | 1 | 1 | 0 |
| 32 KiB | 30 | 30 | 0 | 0 | 0 |
| **Total** | **120** | **103** | **17** | **17** | **14** |

The 17 incomplete attempts are retained and not classified as correctness failures. For 14, the first client-visible chunk was observed after the barrier timeout; these late observations do not pass the barrier. The remaining three barrier-timeout attempts did not have a later first-chunk event in the captured runner event stream.

## 3. Client-observed first-chunk latency

| First chunk | Observations | Minimum (ms) | Median (ms) | Maximum (ms) |
|---|---:|---:|---:|---:|
| 8 KiB | 29 | 4.809 | 5.643 | 5,067.666 |
| 16 KiB | 29 | 5.312 | 6.044 | 5,071.102 |
| 24 KiB | 29 | 5.745 | 6.115 | 7.888 |
| 32 KiB | 30 | 6.058 | 6.541 | 8.117 |

Latency summaries include late observations for timed-out attempts. They are client-observation measurements, not Varnish-internal timings.

## 4. Interpretation

The balanced-order campaign reduces the Phase 12 fixed-order confound. The outcome gradient remains visible across balanced positions: 8 KiB 21/30, 16 KiB 23/30, 24 KiB 29/30 and 32 KiB 30/30 valid reports. This supports a bounded association between the configured first-chunk variants and leader barrier completion in this pinned no-follower Varnish 9.1.0 fixture.

It does not prove a universal size threshold, a specific internal buffering/fetch mechanism, or a Varnish product defect. The three remaining barrier timeouts without a later first-chunk event show that not every incomplete attempt can be explained by delayed delivery alone. Runner event timestamps remain client-side observations.

## 5. Phase 12 rerun comparison

After the Phase 12 workflow path-filter correction, the workflow reran the fixed-order matrix in [run 50849590254](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50849590254), artifact ID `17459830464`, SHA-256 `bbffbe59e64c20e734bdd8a1f1de5315afa7eacddfa298a74c2a8788811a1633`.

That separate fixed-order execution produced 8 KiB 10/30, 16 KiB 21/30, 24 KiB 22/30 and 32 KiB 30/30 valid reports. This differs materially from the first Phase 12 execution (22/30, 20/30, 27/30 and 30/30). Both artifacts are preserved as separate executions. This variability reinforces the need to retain attempt-level evidence and avoid treating one run as a deterministic performance characterization.

## 6. Evidence integrity and limitations

- Raw artifact downloaded and SHA-256 checked against the GitHub artifact digest.
- All 120 scheduled attempts and 30 execution-order records were reconciled.
- Position counts were independently checked; no order-integrity errors.
- No followers or real user identities were used.
- Results apply only to the pinned Varnish image digest, VCL, Compose topology, synthetic origin and runner timeouts.
- No internal waiter attachment, internal buffering state or product-wide behavior is inferred.

## 7. Disposition

Phase 13's balanced-order replication is complete. The result strengthens the bounded observation that first-chunk variants correlate with client-visible leader-barrier completion in this exact setup, while leaving the mechanism unresolved.

A next phase should investigate the remaining barrier timeouts and capture time-correlated origin, backend TCP and client TCP evidence with validated clock domains. It should test one transport/fetch hypothesis at a time and preserve the current no-follower controls. Do not claim a universal Varnish defect or internal mechanism without direct evidence.
