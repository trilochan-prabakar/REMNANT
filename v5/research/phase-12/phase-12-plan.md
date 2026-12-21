# REMNANT V5 — Phase 12 Plan

**Phase:** 12 — Varnish T2 leader first-chunk barrier isolation  
**Status:** Diagnostic campaign queued  
**Date opened:** 2026-12-21

## Motivation

Phase 11 scheduled 30 attempts in each of four cohorts. Only 61/120 attempts produced analysis-valid trial reports; 59 timed out waiting for the leader's first client-visible body chunk before T2 followers were dispatched. The same timeout occurred in the no-follower control.

Earlier Phase 7 diagnostics completed selected 24 KiB and 32 KiB first-chunk schedules, while several 8 KiB/16 KiB/24 KiB schedules did not. Those experiments differed in cohort and diagnostic configuration, so they do not isolate chunk size.

## Research question

With no followers present and all other settings fixed, how does the origin first-chunk payload size relate to client-visible T2 barrier completion on the pinned Varnish 9.1.0 setup?

## Frozen diagnostic matrix

| Cell | First-chunk variant |
|---|---:|
| V12-8K | 8 KiB baseline |
| V12-16K | 16 KiB |
| V12-24K | 24 KiB |
| V12-32K | 32 KiB |

All four cells use no followers, the same leader/tenant-A identity, later chunks and release gates, Varnish image, Compose topology, VCL and runner timeouts (5 s origin gate, 5 s follower observation, 15 s response completion). Only the first tenant-A body variant length changes. Thirty attempts are scheduled per size; no outcome-based stopping or replacement is allowed.

## Captured measures

For every attempt, preserve schedule exit status, analysis-report presence, runner JSONL, origin JSONL, provenance and scenario snapshot. Reconcile:
- valid trial reports and incomplete attempts;
- barrier timeout events;
- first client-observed chunk latency from runner monotonic timestamps;
- whether the first chunk was observed after the barrier timeout.

A late chunk does not retroactively pass the barrier. Missing reports are incomplete attempts, not correctness failures.

## Interpretation limits

- This isolates the leader's client-visible barrier, not follower behavior.
- Runner monotonic timestamps are client observations, not Varnish-internal state.
- Any chunk-size association is limited to the pinned image, VCL, fixture and runner.
- No inference about internal Varnish buffering, waiter attachment or product-wide behavior is permitted from this experiment alone.

## Next decision

If chunk size is associated with barrier completion, a later phase may test a specific streaming/fetch mechanism with targeted native traces. If not, instrument the runner/origin event ordering and transport path before attributing the issue to Varnish.
