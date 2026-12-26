# Phase 18 — Execution and Evidence Audit

**Date:** 2026-12-22  
**Status:** Complete — first execution and two same-seed repeat executions audited; PR-triggered checks passed  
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

## 6. Replication executions and evidence reconciliation

Two additional Phase 18 workflow executions completed successfully on source commit `7569ab7b0fab65997d3de731fde93d8e6c53bbba`. Both completed the full 240-attempt matrix and uploaded artifacts. The push and pull-request workflows each reported success; all 20 PR-triggered V5 workflow runs on this commit completed successfully.

| Execution | Workflow run | Artifact ID | ZIP size | ZIP SHA-256 | Varnish T2 passes |
|---|---:|---:|---:|---|---:|
| First execution (seed 20261223) | [51129433089](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51129433089) | 17578757469 | 2,221,120 | `9c9fa5842621f0f91f2d431839c8595e770a79180eb18af4ccd6d6b74e2f18b5` | 73/120 |
| Repeat execution — push (seed 20261224) | [51135252142](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51135252142) | 17581600147 | 2,334,795 | `5b6000e94084eaefc514b539ce4817d76b50ee1e77ac540f6fa01ee84fef9fd3` | 103/120 |
| Repeat execution — pull request (seed 20261224) | [51135271609](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51135271609) | 17580921195 | 2,237,271 | `45ba2638f0f45d536485392bc9535bd19b1c47369b3aad3895fe944d6ad67ee7` | 77/120 |

Both repeat executions had 120/120 direct-origin passes. Their Varnish outcomes were:

| First chunk | Push repeat | Pull-request repeat |
|---|---:|---:|
| 8 KiB | 20/30 | 19/30 |
| 16 KiB | 24/30 | 6/30 |
| 24 KiB | 29/30 | 22/30 |
| 32 KiB | 30/30 | 30/30 |
| **Total** | **103/120** | **77/120** |

Each repeat artifact contains 240 attempt rows, 30 complete eight-cell blocks, 120 direct-origin and 120 Varnish route assignments, and the expected per-cell execution-position balance. All 240 route manifests, provenance manifests, run manifests and schedule-execution records were parsed and checked. All attempts retained runner and origin event files; all route manifests identify the pinned Varnish image digest. The two workflow runs used distinct controlled-origin image IDs, while retaining the same pinned Varnish image. Both workflow summaries reported zero integrity errors.

The push repeat retained 223 analysis reports and 17 incomplete attempts; the pull-request repeat retained 197 analysis reports and 43 incomplete attempts. Every incomplete attempt in both artifacts failed at the same T2 first-client-body-chunk observation barrier. Incomplete attempts remain in the scheduled denominators and are not recast as correctness failures.

**Schedule-independence qualification:** both repeat workflows used seed `20261224` and their generated schedule files have the same SHA-256 (`d5ecf29c3f6442d58a00ad3c262b005b09571525f73fb12f91e7e6463528b2dd`). They are two separate executions of the same seeded order, not two independently randomized schedules. The original execution used seed `20261223`. Results are therefore reported separately; no 720-attempt pooled estimate or independent-sample claim is made.

### Phase 18 conclusion

Across all three executions, the direct-origin control passed 120/120 attempts each time. The Varnish route showed repeatable but variable T2 observation-timeout behavior: 73/120 in the first execution, 103/120 in the push repeat and 77/120 in the pull-request repeat. The 32 KiB Varnish cell passed 30/30 in all three executions; smaller-size outcomes varied, particularly at 16 KiB. This supports a bounded route-associated observation in the pinned fixture, not a deterministic chunk-size threshold.

The contrast remains limited to the controlled origin, runner, pinned Varnish 9.1.0 image, Compose topology, no-follower T2 scenarios and five-second observation deadline. It does not identify an internal Varnish mechanism, establish a product defect, or support a production timeout recommendation.

Phase 18 execution, replication review, artifact reconciliation and documentation closeout are complete.

## 7. Reproduction and audit files


- [Phase 18 design and reproduction plan](phase-18-design-and-reproduction-plan-2026-12-22.md)
- [Route matrix generator](generate_route_matrix.py)
- [Corrected attempt reconciler](summarize_route_matrix.py)
- [Workflow](../../../.github/workflows/v5-phase18-route-control.yml)
- [Direct-origin Compose override](../../adapters/varnish/compose.phase18-direct-origin.yaml)

The corrected reconciler uses response-header and first-body-chunk events from the same runner task for pass latency, and reports late client-chunk observations separately. The initial workflow's wait-entry-based latency field is superseded by this audit.
