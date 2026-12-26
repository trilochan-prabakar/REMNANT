# Phase 17 — T2 Observation-Timeout Sensitivity Execution and Evidence Audit

**Status:** Two successful same-commit workflow executions inspected; evidence reconciliation passed  
**Date:** 2026-12-22  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**Commit:** `def38503d92d7bbaf57ac1fa3e97967aaababbba`  
**Proxy:** Varnish 9.1.0, pinned image digest `a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff`

## 1. Workflow provenance and artifact identity

Two workflow executions were triggered for the same frozen commit, one by `push` and one by `pull_request`. Both jobs completed successfully, including matrix generation, scenario validation, Varnish/origin startup, all ten randomized blocks, attempt reconciliation, provenance capture and artifact upload.

| Trigger | Workflow run | Artifact ID | Artifact size | ZIP SHA-256 |
|---|---:|---:|---:|---|
| push | [51120028410](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51120028410) | 17575685356 | 1,335,020 bytes | `41d7679a0d1b8c7cd421550e80f63c321f8e68e3bae249c63f9f253e66c9cd3f` |
| pull_request | [51120042607](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51120042607) | 17575801387 | 1,324,466 bytes | `fda0397fc1f2924e9360f01bd2ae78cadeadea12b03af7373ecb4503f8e534cc` |

The two workflow executions are retained as separate replications. Their attempts are **not pooled** into a single 320-trial estimate.

## 2. Design and structural audit

Each artifact contains:
- 16 generated scenarios: 4 first-chunk sizes × 4 observation windows.
- 10 blocks, each with all 16 cells exactly once.
- 160 scheduled attempts and 160 attempt-level TSV rows.
- 10 block-order manifests with every cell occupying a distinct position across the ten blocks.
- 160 runner event files, 160 origin event files, and one execution record per attempt.
- All four source scenario Git blob hashes match the generator's frozen identifiers.

The generated scenarios retain T2-only, no-follower execution, the 15,000 ms response-completion timeout and the pinned origin/proxy fixture. The treatment changes the `follower_observation` per-wait timeout; per-cell identifiers, descriptions, notes and one-repetition scheduling metadata are also generated. All 16 scenarios passed runner validation in both workflow executions.

## 3. Reconciled outcomes

Every attempt in both executions recorded:
- Leader response headers observed: 160/160.
- Origin request received: 160/160.
- Origin first-chunk write/flush event: 160/160.
- No dispatch, origin-arrival or response-header timeout.
- Every incomplete attempt timed out specifically while waiting for the leader's first client-visible body chunk.

| First chunk | Deadline | Push run valid | PR run valid |
|---|---:|---:|---:|
| 8 KiB | 5,000 ms | 2/10 | 0/10 |
| 8 KiB | 6,000 ms | 2/10 | 2/10 |
| 8 KiB | 7,500 ms | 5/10 | 5/10 |
| 8 KiB | 10,000 ms | 6/10 | 6/10 |
| 16 KiB | 5,000 ms | 6/10 | 6/10 |
| 16 KiB | 6,000 ms | 3/10 | 4/10 |
| 16 KiB | 7,500 ms | 6/10 | 4/10 |
| 16 KiB | 10,000 ms | 4/10 | 3/10 |
| 24 KiB | 5,000 ms | 8/10 | 8/10 |
| 24 KiB | 6,000 ms | 4/10 | 5/10 |
| 24 KiB | 7,500 ms | 9/10 | 10/10 |
| 24 KiB | 10,000 ms | 8/10 | 7/10 |
| 32 KiB | 5,000 ms | 10/10 | 10/10 |
| 32 KiB | 6,000 ms | 10/10 | 10/10 |
| 32 KiB | 7,500 ms | 10/10 | 10/10 |
| 32 KiB | 10,000 ms | 10/10 | 10/10 |

Per execution:
- Push: 103 valid reports, 57 incomplete reports/barrier timeouts.
- Pull request: 100 valid reports, 60 incomplete reports/barrier timeouts.
- Both summarizers reconciled all 160 rows with zero integrity errors.

The 5,000 ms arm is an internal control in each campaign, not a historical comparison. Run-to-run variation is visible, so the two executions remain separately reported.

## 4. Late client-stream observations

The runner/origin JSONL files were independently inspected for all incomplete attempts.

| Measure | Push run | Pull request run |
|---|---:|---:|
| First-body-chunk barrier timeouts | 57 | 60 |
| `response_chunk_observed` recorded after timeout | 54 | 58 |
| No client response-chunk event before cleanup | 3 | 2 |
| Late-event delay, min / median / max | 1.063 / 1.246 / 1.841 ms | 1.215 / 1.441 / 2.051 ms |

Across the two separately retained executions, 112 timeout attempts recorded the first client-side response-stream chunk approximately 1–2 ms after the runner emitted its timeout event. Five attempts had no client response-chunk event before failure cleanup, although the origin had recorded its first-chunk write/flush event.

This is direct runner-side evidence that many incomplete attempts sit very close to the configured observation boundary. It is not proof of packet arrival time, Varnish internal buffering, waiter registration, fetch state or the cause of the five attempts with no client chunk event. The origin event records the origin's write/flush operation, not delivery to the proxy or client.

## 5. Interpretation

**Bounded finding:** The five-second T2 first-body-chunk observation deadline is materially implicated in the 8 KiB fixture: both executions show the same increasing valid-report counts as the deadline is extended (push 2→2→5→6; pull request 0→2→5→6). The 32 KiB fixture completes 10/10 at every deadline in both runs.

The 16 KiB and 24 KiB results are not monotonic with increasing deadlines, and run-to-run differences remain. Therefore the evidence does **not** support a universal claim that longer deadlines consistently improve T2 completion across all chunk sizes. It supports a chunk-size-dependent, fixture-bounded deadline sensitivity, strongest and most repeatable for the 8 KiB condition.

The treatment parameter is applied separately to multiple waits in the runner, but all 320 attempts reached the origin and observed leader headers; all 117 incomplete attempts were specifically first-body-chunk wait timeouts. Thus the observed incomplete outcomes in these runs are not header-wait failures. The configured timeout is a per-wait deadline, not a single end-to-end duration.

These diagnostic samples (10 attempts per cell per execution) do not estimate universal reliability and do not justify a production timeout recommendation.

## 6. Evidence integrity and limitations

- Both artifacts contain 160 rows, 16 cells, 10 complete blocks and all expected attempt directories.
- Every block contains all 16 unique cells; every cell occupies ten distinct positions across the ten blocks.
- All generated scenarios pass the structural configuration audit and runner validation.
- Both summaries report zero integrity errors.
- Incomplete attempts remain in scheduled denominators and are not counted as correctness failures or capability passes.
- No packet capture was performed in Phase 17.
- The two workflow runs share the same commit and deterministic block schedule; they are useful execution replications but are not pooled as 320 independent trials.
- No universal proxy behavior, product defect, internal Varnish mechanism or production timeout setting is inferred.

## 7. Exit decision

Phase 17's execution and evidence-reconciliation exit criteria are satisfied for the two inspected workflow artifacts. The experiment establishes a bounded diagnostic result and narrows the next research question: why the 8 KiB condition remains sensitive to the runner's client-observation deadline while the 16/24 KiB conditions are non-monotonic and 32 KiB is stable in this fixture.

The manuscript should cite this audit rather than claim a general timeout remedy. PR #18 remains open, draft and unmerged.
