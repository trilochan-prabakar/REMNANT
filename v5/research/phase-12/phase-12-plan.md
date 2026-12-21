# REMNANT V5 — Phase 12 Plan

**Phase:** 12 — Varnish T2 leader first-chunk barrier isolation  
**Status:** First diagnostic campaign complete; bounded size association observed; internal cause unresolved  
**Date opened:** 2026-12-21  
**Execution audit:** [Phase 12 execution and evidence audit](phase-12-execution-and-evidence-audit-2026-12-21.md)

## Motivation

Phase 11 scheduled 30 attempts in each of four cohorts. The first execution produced 61/120 valid reports; 59 timed out waiting for the leader's first client-visible body chunk before T2 followers were dispatched. The same timeout occurred in the no-follower control. Two corrected repeat executions produced 76/120 and 86/120 valid reports, respectively, confirming substantial run-to-run variability in barrier completion.

## Research question

With no followers present and all other settings fixed, how does the origin first-chunk payload size relate to client-visible T2 barrier completion on the pinned Varnish 9.1.0 setup?

## Frozen diagnostic matrix and result

| Cell | First-chunk variant | Valid reports / scheduled | Incomplete |
|---|---:|---:|---:|
| V12-8K | 8 KiB | 22/30 | 8 |
| V12-16K | 16 KiB | 20/30 | 10 |
| V12-24K | 24 KiB | 27/30 | 3 |
| V12-32K | 32 KiB | 30/30 | 0 |

All four cells used no followers, the same leader/tenant-A identity, later chunks and release gates, Varnish image, Compose topology, VCL and runner timeouts (5 s origin gate, 5 s follower observation, 15 s response completion). Only the first tenant-A body variant length changed. Thirty attempts were scheduled per size; no outcome-based stopping or replacement occurred.

All 21 incomplete attempts recorded the first client-visible chunk after the five-second barrier timed out. The late chunk did not retroactively pass the barrier. All 99 valid reports completed the expected leader-first-chunk/T2 barrier sequence.

## Interpretation

The pinned no-follower fixture shows an association between first-chunk size and barrier completion. The results are not strictly monotonic across 8, 16 and 24 KiB, while 32 KiB completed 30/30. This is a bounded observation, not a universal size threshold or proof of Varnish's internal buffering/fetch mechanism.

## Captured measures

For every attempt, the artifact preserves schedule exit status, analysis-report presence, runner JSONL, origin JSONL, provenance and scenario snapshot. Reconciliation counts valid trial reports and incomplete attempts separately and retains late first-chunk observations.

## Interpretation limits

- This isolates the leader's client-visible barrier, not follower behavior.
- Runner monotonic timestamps are client observations, not Varnish-internal state.
- Any chunk-size association is limited to the pinned image, VCL, fixture and runner.
- No inference about internal Varnish buffering, waiter attachment or product-wide behavior is permitted from this experiment alone.

## Next decision

Proceed to a targeted trace-completeness and transport/origin timing diagnostic. Establish clock-domain alignment and capture completeness before testing one candidate streaming/fetch mechanism at a time. Preserve the 8/16/24/32 KiB controls and do not change follower cohorts or infer internal waiter attachment from shared origin events.
