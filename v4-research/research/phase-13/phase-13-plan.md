# REMNANT V5 — Phase 13 Plan

**Phase:** 13 — Balanced-order replication of the Varnish T2 first-chunk barrier sweep  
**Status:** Completed; order balance verified; bounded association reproduced  
**Date opened:** 2026-12-21  
**Execution audit:** [Phase 13 execution and evidence audit](phase-13-execution-and-evidence-audit-2026-12-21.md)

## Motivation

Phase 12's first campaign ran the four sizes in fixed order (8 → 16 → 24 → 32 KiB), confounding size with execution position, elapsed campaign time and possible warm-up/state effects. A subsequent fixed-order rerun also showed substantial variation in completion rates. Phase 13 balances each size across all four execution positions.

## Research question

Under the same pinned no-follower Varnish 9.1.0 fixture, does the difference in T2 leader first-chunk barrier completion persist when first-chunk sizes are balanced across execution positions?

## Frozen design

- Four cells: 8, 16, 24 and 32 KiB.
- Thirty blocks; one attempt per size per block (120 attempts total).
- Four-position Latin-square rotation, repeated across 30 blocks.
- Each size occupies each execution position seven or eight times.
- No followers in any scenario.
- Same Varnish 9.1.0 image digest, VCL, Compose topology, leader identity, later body chunks/release gates and runner timeout settings.
- No outcome-based stopping, replacement or selective exclusion.

## Reconciled results

| Cell | Valid reports | Incomplete | Barrier timeouts | Late first chunks |
|---|---:|---:|---:|---:|
| 8 KiB | 21/30 | 9 | 9 | 8 |
| 16 KiB | 23/30 | 7 | 7 | 6 |
| 24 KiB | 29/30 | 1 | 1 | 0 |
| 32 KiB | 30/30 | 0 | 0 | 0 |

All 30 blocks contained four order records, every scenario appeared once per block, and each size occupied every execution position seven or eight times. The order-integrity check reported zero errors.

## Interpretation

The balanced-order campaign reduces the fixed-order confound and retains an outcome gradient across sizes in this pinned no-follower fixture. This supports a bounded association between configured first-chunk variants and client-visible leader-barrier completion. It does not establish a universal size threshold, internal Varnish mechanism or product defect. Three timeout attempts had no later first-chunk event in the captured runner stream; their cause remains unresolved.

## Next decision

Investigate the remaining barrier timeouts using time-correlated origin, backend TCP and client TCP evidence with validated clock domains. Test one transport/fetch hypothesis at a time, preserve no-follower controls and avoid internal-state claims without direct evidence.
