# Phase 18 — Varnish-Path Versus Direct-Origin First-Chunk Observation

**Status:** Design frozen; matrix generator, route-control workflow, summarizer and additive runner wait-start event implemented; execution and artifact audit pending  
**Date:** 2026-12-22  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**Proxy:** Varnish Cache 9.1.0, pinned image digest `a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff`

## 1. Motivation

Phase 17 found that the 8 KiB no-follower T2 condition improved from 0–2/10 valid reports at the 5-second deadline to 6/10 at 10 seconds in both same-commit executions. The 32 KiB condition completed 10/10 at every deadline, while 16 and 24 KiB were non-monotonic. Across the two runs, 112 of 117 first-chunk timeouts were followed by a runner-side `response_chunk_observed` event roughly 1–2 ms after the timeout event.

Phase 17 changed the runner observation deadline, not the request path. Phase 18 therefore holds the deadline fixed and compares the same runner/origin workload through the pinned Varnish listener and through a direct-origin listener. A direct-origin result is a harness/path control, not a proxy capability result.

## 2. Research question and hypothesis

**Question:** Under the same no-follower T2 scenario, fixed observation deadline and controlled origin, how do first-client-chunk observation latency and timeout frequency differ between the direct-origin path and the Varnish 9.1.0 path across the four established first-chunk sizes?

**H1 (diagnostic):** If the earlier late first-chunk observations are specific to the Varnish path or its interaction with the test topology, the direct-origin control should show materially different first-chunk latency/completion distributions under the same runner and origin fixture.

This hypothesis does not assume that Varnish itself is defective. The route treatment includes the additional proxy hop and its associated network/runtime path; the experiment cannot isolate an internal Varnish mechanism.

## 3. Frozen factors and route treatments

Four existing no-follower T2 scenarios remain the source fixtures:

| Size label | Frozen source scenario |
|---|---|
| 8 KiB | `E10-T2-follower-matrix-none-8k.example.yaml` |
| 16 KiB | `V12-no-follower-t2-first-chunk-16k.example.yaml` |
| 24 KiB | `V12-no-follower-t2-first-chunk-24k.example.yaml` |
| 32 KiB | `V12-no-follower-t2-first-chunk-32k.example.yaml` |

The generator must verify the source Git blob IDs before deriving one-repetition snapshots. It must verify T2-only execution, zero followers, the original 5,000 ms `follower_observation` deadline, 15,000 ms `response_completion` timeout, and the existing origin gate/chunk structure.

Two route arms are used:

1. **Varnish path:** runner requests `http://127.0.0.1:8084`, through the pinned Varnish 9.1.0 listener.
2. **Direct-origin control:** runner requests `http://127.0.0.1:8088`, published only for this workflow through a Compose override. The same controlled origin and control API are used; Varnish remains running for environment parity but is bypassed for this request.

The only experimental treatment is route. Chunk size is a stratification factor. The runner, origin image, origin scenario, timeout values, host, workflow image and control plane remain fixed. The workflow records the selected route and URL in a per-attempt route manifest. Unique experiment IDs prevent cross-attempt cache-key reuse. The Varnish configuration and direct-origin routing must be recorded separately in every attempt's route manifest.

## 4. Design and workload

- 4 chunk sizes × 2 route arms = 8 cells.
- 30 attempts per cell = 240 scheduled attempts.
- 30 complete randomized blocks; every block contains all eight cells exactly once.
- A seeded base permutation with cyclic rotations balances each cell across execution positions (each position occurs three or four times per cell).
- One repetition per generated scenario; block scheduling controls the attempt count.
- Fixed 5,000 ms `follower_observation` and 15,000 ms `response_completion`; no timeout arms are varied.
- No followers; T2 only.
- No packet capture. Runner and origin JSONL events, scenario snapshots, route manifests, analysis reports and runtime provenance are retained.
- Incomplete attempts remain in scheduled denominators.

The two route arms must be interleaved within each block. Do not run all direct-origin attempts first and all Varnish attempts second.

## 5. Runner instrumentation

Add an additive runner event immediately before the T2 first-chunk oneshot wait:

- Event: `t2_first_chunk_wait_started`
- Payload: configured wait deadline in milliseconds, barrier name, and confirmation that leader response headers and the origin's first-chunk event have already been observed.

The existing `response_chunk_observed` event records the client-side stream read, and `schedule_observation_failed` records a failed wait. Their `monotonic_ns` values share the runner process clock domain. The new event permits calculation of wait-start-to-first-chunk latency and explicit comparison with the configured deadline without comparing clocks across processes.

This instrumentation must not change timeout behavior, request construction, body consumption, chunk release, or task scheduling beyond the event write itself. The event source remains a client-side observation, not proxy-internal evidence.

## 6. Outcomes and reconciliation

For every scheduled attempt, record:

1. Route arm, chunk-size stratum, block and execution position.
2. Runner exit code and analysis-report presence/validity.
3. Leader response-header observation.
4. Presence and time of `t2_first_chunk_wait_started`.
5. Presence and time of first `response_chunk_observed`.
6. First-chunk wait timeout and exact failure reason.
7. Whether a response chunk was observed after timeout, and its runner-process monotonic delay.
8. Origin request receipt and first-chunk write/flush event.
9. Scenario snapshot, route manifest, provenance and relevant Compose image/config records.

The summarizer must reconcile exactly 240 scheduled rows, all 30 block manifests, all eight cells, and the expected runner/origin event files. Missing or duplicate evidence is an integrity error, not an experiment outcome. A runner timeout remains incomplete, not a correctness failure or capability pass.

Report each route × size cell with scheduled, valid, incomplete, header-observed, first-chunk-observed-before-deadline and late-read counts. Report latency distributions only for attempts with an observed first chunk, while keeping incomplete attempts in the denominators.

## 7. Interpretation rules

- If direct-origin attempts complete promptly while Varnish-path attempts show late reads/timeouts, the difference is localized to the added Varnish path/topology interaction under this fixture; it does not identify an internal Varnish mechanism.
- If both routes show similar latency and timeout patterns, the runner/origin/host environment remains a plausible contributor; do not attribute the effect to Varnish.
- If both routes complete reliably, the Phase 17 behavior may be intermittent or sensitive to execution conditions not reproduced here.
- If route differences vary by chunk size, report the interaction descriptively and preserve all per-cell outcomes.
- Origin write/flush events do not prove delivery to the proxy or client.
- Runner events do not prove packet arrival or internal proxy buffering, fetch state, waiter registration or attachment.
- Do not pool route arms or chunk sizes. Do not infer a universal proxy behavior, product defect, production timeout recommendation or universal size threshold.
- Thirty attempts per cell are a bounded diagnostic replication, not a universal reliability estimate.

## 8. Exit criteria

Phase 18 is complete only when:
- all four source scenario blob hashes and invariants are verified;
- the direct-origin Compose override exposes only the intended origin data port and the normal Varnish path remains unchanged;
- all eight generated scenarios validate;
- all 30 block manifests contain all eight cells exactly once and pass position-balance checks;
- all 240 attempt directories are retained or their setup failures are explicitly represented;
- the summarizer reconciles 240 scheduled rows with zero missing-evidence integrity errors;
- route × size outcomes and runner-clock latency distributions are reported;
- artifacts, image/config provenance and SHA-256 identities are recorded;
- the bounded interpretation and limitations are added to the Phase 18 audit and V5 README.

A green workflow is not itself a research finding. The experiment is complete only after artifact inspection and reconciliation.
