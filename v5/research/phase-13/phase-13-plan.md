# REMNANT V5 — Phase 13 Plan

**Phase:** 13 — Balanced-order replication of the Varnish T2 first-chunk barrier sweep  
**Status:** Implementation committed; workflow execution pending  
**Date opened:** 2026-12-21  
**Predecessor:** [Phase 12 execution and evidence audit](../phase-12/phase-12-execution-and-evidence-audit-2026-12-21.md)

## Motivation

Phase 12 completed 30 attempts per size and observed 22/30, 20/30, 27/30 and 30/30 valid reports for 8, 16, 24 and 32 KiB, respectively. However, the workflow always ran the four sizes in fixed order (8 → 16 → 24 → 32 KiB) within each block. Size was confounded with execution position, elapsed campaign time and possible warm-up/state effects. Phase 12 is therefore descriptive and cannot establish a chunk-size effect.

## Research question

Under the same pinned no-follower Varnish 9.1.0 fixture, does the difference in T2 leader first-chunk barrier completion persist when first-chunk sizes are balanced across execution positions?

## Frozen design

- Four cells: 8, 16, 24 and 32 KiB.
- Thirty blocks; one attempt per size per block (120 attempts total).
- Four-position Latin-square rotation: block 1 runs 8/16/24/32; block 2 runs 16/24/32/8; block 3 runs 24/32/8/16; block 4 runs 32/8/16/24; repeat the four-block cycle.
- Each size occupies each execution position seven or eight times across 30 blocks.
- No followers in any scenario.
- Keep the Varnish 9.1.0 image digest, VCL, Compose topology, leader identity, later body chunks/release gates and runner timeout settings unchanged.
- No outcome-based stopping, replacement or selective exclusion. Preserve every schedule record, runner/origin event file, report, provenance snapshot and execution-order record.

## Measures

Per size: scheduled attempts, valid trial reports, incomplete attempts, runner nonzero exits, barrier timeouts, late first-chunk observations and client-observed first-chunk latency. Also report the exact count of each size in each of the four execution positions and validate that each count is seven or eight.

## Interpretation

The balanced order reduces the fixed position confound but does not eliminate all temporal or shared-container effects. Report per-block and per-position behavior, preserve incomplete attempts and avoid causal claims if substantial order or drift effects remain. A client-observed first chunk is not proof of Varnish internal buffering or waiter attachment.

## Next decision

If the size pattern persists across balanced positions, plan a targeted transport/origin trace experiment with explicit clock-domain validation. If the pattern weakens or follows position, investigate warm-up, process state and fixture order before testing a Varnish-specific mechanism.
