# REMNANT V4 Phase 3 — Deterministic Cohort Scheduling

**Status:** Multi-participant barriers, named multi-phase coordinator, and reusable synthetic experiment runner implemented and CI-validated on 7 December 2026 at commit `66ed50c7d5e482497b17e66cca832ba6cc4f931c`. See [workflow run 47785520724](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47785520724).

## Delivered

`CohortBarrier` coordinates a declared group of two to 64 synthetic participants at a named experiment checkpoint.

- Participant labels are declared up front and must be unique.
- Unknown and duplicate arrivals are rejected.
- The controller can wait until all declared participants have arrived.
- Release is rejected until every participant has arrived.
- All participants remain held until explicit controller release.
- Participant and controller timeouts abort the cohort and unblock waiters.
- Explicit aborts unblock both participant waiters and controller arrival waiters.
- Event journal records participant arrivals, controller release, and participant release observations.
- Free-form abort reasons are not persisted in event metadata.

A cohort barrier proves that its registered participants reached a framework-controlled checkpoint. It does not prove that an external proxy internally designated a request as leader/follower or reached an undocumented coalescing phase.

## Intended use

The scheduler can use separate cohort barriers for lifecycle checkpoints such as:

1. Leader request admitted by the test harness.
2. Follower request admitted by the test harness.
3. Both participants released to issue requests.
4. Origin observes a request.
5. Controller releases the origin's configured response gate.
6. Each client receives its own response.

The actual proxy coalescing event must be established through an adapter-supported observation or controlled proxy instrumentation. Timing-only inference is not accepted.

## Named phase coordinator

`PhaseScheduler` registers distinct named cohorts, provides lookup and wait/release operations, can abort all unreleased phases, and returns stable sorted snapshots. It shares one event journal across the registered phases so a multi-phase schedule can be reconstructed from a single ordered timeline.

## Tests

- Two-participant coordinated arrival and release.
- Premature release rejection.
- Unknown and duplicate participant rejection.
- Participant timeout and cohort abort.
- Controller timeout waiting for all participants.
- Multiple named phases, duplicate/unknown phase rejection, and abort-all behavior.
- Unblocking of all waiters on abort.

## Remaining work

- Declarative schedule model and validation.
- Per-participant task lifecycle and cancellation.
- Multiple named phase gates per experiment.
- Event correlation across client, proxy adapter, authentication helper, and origin.
- Adapter capability declarations for observable coalescing events.
