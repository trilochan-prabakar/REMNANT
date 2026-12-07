# REMNANT V4 Phase 1 — Controlled Origin and Event Model

**Status:** Implemented and CI-validated on 7 December 2026 at commit `66ed50c7d5e482497b17e66cca832ba6cc4f931c`. See [workflow run 47785520724](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47785520724).

## Delivered components

### Event journal
- Immutable event records with unique event IDs, experiment IDs, monotonically increasing sequence numbers, UTC timestamps, optional request correlation IDs, and principal labels.
- Thread-safe append/snapshot operations.
- Scalar-only metadata with explicit rejection of sensitive field names and non-scalar values.
- Event values do not include request bodies, credentials, cookies, tokens, canary values, or secret material.

### Deterministic barriers
- One-shot asynchronous checkpoints.
- Separate participant-arrival and controller-release operations.
- Controller release is rejected until a participant has reached the checkpoint.
- Explicit timeout, abort, and duplicate-release behavior.
- A barrier proves arrival at a framework-controlled checkpoint only. It does not claim visibility into an external proxy's private internal state.

### Controlled origin
- Synthetic principal/resource grants and revocation.
- Per-principal, per-resource HMAC-derived canaries.
- Explicit authorization observations and correlated event records.
- Resource content updates for controlled experiments.
- Optional pre-authorization barrier per resource, supporting both a one-participant gate and a named multi-principal cohort.
- Optional bounded response delay for timing experiments (not treated as phase evidence).
- Optional chunked response streaming with per-chunk event records.
- Health endpoint and no interactive API documentation.
- No production identity provider, external credentials, or real user data.

## Event sequence

A normal authorized request records:

1. `request.received`
2. `authorization.decided`
3. `origin.response_ready`
4. Zero or more `origin.body_chunk_emitted` events when streaming is configured

A request with an attached pre-authorization barrier additionally records:

1. `scheduler.barrier_reached`
2. Waits for explicit controller release
3. `scheduler.barrier_released`

The event journal assigns a single increasing sequence across the experiment, allowing independent request timelines to be reconstructed without relying solely on wall-clock ordering.

## Public API

The following phase-one primitives are exported from `remnant.v4`:

- `EventJournal`, `EventType`, `ExperimentEvent`
- `AsyncBarrier` and its explicit lifecycle exceptions
- `OriginLab`, `OriginObservation`

## Validation

V4 tests cover:
- Event ordering, unique IDs, immutability, and metadata rejection.
- Barrier arrival, release, timeout, abort, and one-shot semantics.
- Per-principal authorization and distinct canaries.
- Revocation behavior.
- Correlation of origin events by request ID.
- Barrier-controlled request progression.
- Streaming response chunk event ordering.
- Public API exports.

The V4 GitHub Actions workflow runs the complete existing V1/V2/V3/V4 test suite on Python 3.12 with Redis 7, then compiles the V4 package. Phase 1 is not considered CI-verified until a workflow run for the relevant head commit has completed successfully.

## Known limitations

- The origin fixture is in-process and intended for deterministic unit/integration tests; it is not yet a standalone lab service.
- An optional authentication controller can share the origin's event journal; authentication decisions are evaluated after the pre-authorization barrier and correlated with the origin request ID.
- The barrier currently gates the origin's pre-authorization point. Proxy-internal coalescing lifecycle points require adapter-specific instrumentation or independently observable events and are not inferred from this origin barrier.
- Authentication state transitions are a later phase.
- The event journal is currently in-memory; durable V4 evidence storage is a later phase.
