# Phase 18 — Execution and Evidence Audit

**Date:** 2026-12-22  
**Status:** First execution completed and artifact inspected; corrected timing reconciliation committed; randomized replication queued  
**Research question:** Does first-client-chunk observation differ between the direct-origin control and the pinned Varnish route under the same no-follower T2 fixture?

## 1. Execution provenance

- Workflow run: [51129433089](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51129433089)
- Source commit: `33f44ae3939c40e7c6ad62dfc0e0e3b871ca9295`
- Artifact ID: `17578757469`
- Artifact: `remnant-v5-phase18-route-control`
- ZIP size: 2,221,120 bytes
- ZIP SHA-256: `9c9fa5842621f0f91f2d431839c8595e770a79180eb18af4ccd6d6b74e2f18b5`
- Artifact retention expiry: 2027-01-21
- Varnish image reference: `varnish:9.1.0@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff`
- Captured Varnish image ID: `sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff`
- Captured controlled-origin image ID: `sha256:79e0f1acd33f50fe04179c27b886f2db765d40aa1e72088c4c896c9cd5509822`

All 240 attempt provenance files recorded the same pinned Varnish image ID and the same controlled-origin image ID. The workflow's validation, scenario generation, scenario validation, Compose startup, 30-block execution, original reconciliation, provenance capture, cleanup and artifact upload steps all completed successfully.

## 2. Schedule and evidence integrity

- 30 blocks × 8 cells = 240 scheduled attempts.
- 120 direct-origin attempts and 120 Varnish-route attempts.
- Four sizes per route: 8, 16, 24 and 32 KiB.
- Each block contains all eight route × size cells exactly once.
- Each cell occupies all eight execution positions across the 30 blocks; each position occurs three or four times per cell.
- 240 scenario snapshots, route manifests, execution manifests and provenance files were retained.
- 240 runner event files and 240 origin event files were present.
- 193 completed analysis reports and recipient-results files were retained; 47 incomplete attempts were preserved without an analysis report.
- All 240 origin requests, origin first-chunk write/flush events and runner response-header observations were present.
- The original workflow reconciler reported 240 rows and zero integrity errors. Independent artifact inspection also reconciled all 240 rows, route assignments, image identities and block-position balance with zero integrity errors.

All 47 incomplete attempts failed at the same T2 observation barrier:
`timed out waiting for leader client first body chunk before T2 followers`.
There were no dispatch or response-header observation timeouts.

## 3. Outcome matrix

| First chunk | Direct-origin T2 passes | Varnish T2 passes | Varnish T2 timeouts |
|---|---:|---:|---:|
| 8 KiB | 30/30 | 8/30 | 22/30 |
| 16 KiB | 30/30 | 12/30 | 18/30 |
| 24 KiB | 30/30 | 23/30 | 7/30 |
| 32 KiB | 30/30 | 30/30 | 0/30 |
| **Total** | **120/120** | **73/120** | **47/120** |

The first-run direct-origin control passed in all 120 attempts. The Varnish route passed in 73/120 attempts. The difference is concentrated in the 8, 16 and 24 KiB conditions; the 32 KiB condition passed in every attempt.

## 4. Corrected client-side timing audit

### 4.1 Why the first timing calculation was rejected

The initial summarizer calculated latency from `t2_first_chunk_wait_started` to `response_chunk_observed`. Raw runner event logs showed that the response-stream task can read and record the first body chunk before the coordinator has completed its separate origin-event and response-header waits and emits the T2 wait-entry marker. Consequently, successful trials could show negative differences. The original latency column was invalid and is not used in this audit.

The event was subsequently renamed `t2_first_chunk_barrier_wait_entered` to make its control-flow role explicit. It remains a coordinator-side marker and is not a valid first-body-byte timing origin.

### 4.2 Valid event pair

The corrected analysis uses:
- `response_headers_observed`: emitted by the runner's request-capture task after receiving the response headers.
- First `response_chunk_observed`: emitted by that same task when it reads the first response body chunk.

These timestamps share the same runner-process monotonic clock and are emitted in the same request task. The corrected latency is the difference between these two client-observable events. It does not measure proxy-internal processing or network packet arrival.

| Route | Size | Barrier passes | Pass-only median header-to-first-chunk |
|---|---:|---:|---:|
| Direct origin | 8 KiB | 30/30 | 0.157 ms |
| Direct origin | 16 KiB | 30/30 | 0.154 ms |
| Direct origin | 24 KiB | 30/30 | 0.166 ms |
| Direct origin | 32 KiB | 30/30 | 0.164 ms |
| Varnish | 8 KiB | 8/30 | 0.173 ms |
| Varnish | 16 KiB | 12/30 | 0.156 ms |
| Varnish | 24 KiB | 23/30 | 0.164 ms |
| Varnish | 32 KiB | 30/30 | 0.172 ms |

Pass-only latency is reported only for attempts that passed the T2 barrier. It must not be read as a latency estimate for all scheduled Varnish attempts.

### 4.3 Client chunks observed after the barrier timeout

Of the 47 Varnish T2 timeouts:
- 40 subsequently recorded a client-side `response_chunk_observed` event.
- 7 had no client response-chunk event before cleanup (five in the 8 KiB condition and two in the 16 KiB condition).
- For the 40 late observations, the median delay from the timeout event to the first subsequent response-chunk event was:
  - 8 KiB: 1.288 ms (17 observations; range 1.069–1.516 ms).
  - 16 KiB: 1.299 ms (16 observations; range 1.173–1.534 ms).
  - 24 KiB: 1.334 ms (7 observations; range 1.228–1.443 ms).

This supports a narrow observation: most timed-out Varnish-path attempts recorded a first client body-chunk read shortly after the runner's five-second T2 deadline. The seven remaining attempts had no such event before cleanup. The runner log does not establish packet arrival time or why the event was absent in those seven attempts.

## 5. Bounded interpretation

Under this pinned origin, runner, Varnish image, Compose topology, scenario set and five-second T2 observation deadline, the direct-origin control passed all attempts while the Varnish route exhibited chunk-size-dependent T2 barrier timeouts. The successful attempts on both routes had similar sub-millisecond header-to-first-chunk client-observation times; the principal difference is the occurrence of timeout outcomes, not a demonstrated large latency difference among successful trials.

The contrast localizes the observed behavior to the added Varnish-path/topology interaction in this test fixture. It does not isolate Varnish internal buffering, fetch state, waiter behavior, socket scheduling, or a product defect. The direct-origin arm bypasses the proxy and is a harness/path control, not a proxy capability or correctness score.

Origin `origin_chunk_sent` records an origin-side write/flush event; it does not prove delivery to Varnish or the client. Runner `response_chunk_observed` records a client-side stream read; it does not reveal proxy internals. No production timeout recommendation, universal chunk-size threshold, general Varnish defect or cross-proxy claim follows from this experiment.

The first run is one bounded execution. A second execution with a different randomized block seed is being run as a replication. Its outcomes will be reported separately rather than pooled as 480 independent attempts.

## 6. Reproduction and audit files

- [Phase 18 design and reproduction plan](phase-18-design-and-reproduction-plan-2026-12-22.md)
- [Route matrix generator](generate_route_matrix.py)
- [Corrected attempt reconciler](summarize_route_matrix.py)
- [Workflow](../../../.github/workflows/v5-phase18-route-control.yml)
- [Direct-origin Compose override](../../../adapters/varnish/compose.phase18-direct-origin.yaml)

The corrected reconciler uses response-header and first-body-chunk events from the same runner task for pass latency, and reports late client-chunk observations separately. The initial workflow's wait-entry-based latency field is superseded by this audit.
