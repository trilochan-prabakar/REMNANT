# Phase 2 — Controlled Origin Implementation Notes

## Delivered component
The Go origin exposes separate data and control handlers, launched on independent listeners. Defaults bind both to loopback. The control listener supports an optional shared secret header.

## Gate semantics
- Header gate: all requests for one experiment wait until the header release is broadcast.
- Body gate: all requests wait until body release.
- Chunk barrier: the first chunk is emitted after the body gate; each subsequent release increments a shared counter and wakes every waiting request. This is a broadcast barrier, not a consumable semaphore.
- Abort: wakes requests waiting at any gate. It does not claim to retract bytes already delivered.

These semantics allow T0/T1/T2 scheduling. The runner must still observe the corresponding client-side boundary before advancing its phase; the origin cannot infer that a proxy follower attached.

## Event contract
Events use schema version 1.0.0, UUID event IDs, per-process sequence numbers, UTC and process-relative monotonic timestamps, component/event type, synthetic request/recipient correlation, evidence grade/source, and bounded metadata. Raw request credentials and response bodies are not recorded. Per-chunk SHA-256 digests are evidence about the bytes emitted by this origin, not proof of bytes received by every client.

## Limits and safety
Control request bodies are capped at 1 MiB; total response body at 4 MiB; at most 128 chunks and 64 configured headers. Hop-by-hop and transport-owned headers are rejected. Use synthetic data only. The control plane must remain loopback/private and must not be published to the internet.

## Phase 2 acceptance boundary
The module includes unit/loopback tests and a dedicated CI workflow running race-enabled tests, coverage and go vet. A successful commit is not treated as passing CI; the workflow result must be inspected separately. Proxy interoperability, runner synchronization, and actual T0/T1/T2 proxy experiments belong to later phases.
