# Phase 17 — T2 Observation-Timeout Sensitivity Experiment

**Status:** Two same-commit workflow executions completed and audited; see the [execution and evidence audit](phase-17-execution-and-evidence-audit-2026-12-22.md)  
**Date:** 2026-12-22  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**Proxy:** Varnish 9.1.0, pinned image digest  
**Workflow:** `.github/workflows/v5-phase17-t2-timeout-sensitivity.yml`

## 1. Motivation

Phases 12–16 repeatedly observed incomplete Varnish T2 attempts at the runner's five-second client-observation barrier. Phase 16 reconciled two Phase 14 TCP artifacts and found that, among attempts with a barrier timeout, the runner often emitted `response_chunk_observed` only after `schedule_observation_failed`. That evidence narrows the issue to the runner's client-observation deadline but does not establish why the response stream becomes readable late.

Phase 17 tests deadline sensitivity directly. It does not change Varnish, VCL, the origin response, the chunk gates, the proxy image or the response-completion timeout.

## 2. Research question and hypothesis

**Question:** For the pinned no-follower Varnish T2 fixture, how does the configured runner observation deadline affect whether response headers and the first body-stream chunk are observed before the deadline, across the existing four first-chunk sizes?

**H1 (diagnostic):** Increasing the runner's `follower_observation` deadline from 5,000 ms to longer windows will reduce first-chunk observation timeouts for at least some size conditions if the prior incomplete outcomes are deadline-sensitive.

This is a diagnostic hypothesis, not an expectation that Varnish is defective or that a longer timeout is the correct production setting.

## 3. Frozen factors and treatment arms

Four source scenarios are hash-pinned to their existing Git blob IDs:

| First chunk | Frozen source scenario |
|---|---|
| 8 KiB | `E10-T2-follower-matrix-none-8k.example.yaml` |
| 16 KiB | `V12-no-follower-t2-first-chunk-16k.example.yaml` |
| 24 KiB | `V12-no-follower-t2-first-chunk-24k.example.yaml` |
| 32 KiB | `V12-no-follower-t2-first-chunk-32k.example.yaml` |

Each source has one leader, zero followers, T2 only, an origin gate of 5,000 ms, and a response-completion timeout of 15,000 ms. The generator verifies these invariants and refuses to run if a source file changes.

The only changed experimental configuration field is `timeouts_ms.follower_observation`. The generator also sets per-cell metadata (`scenario_id`, `description`, `notes`) and fixes each generated execution to one repetition so the block schedule controls the attempt count:

- 5,000 ms — repeat of the original observation window.
- 6,000 ms.
- 7,500 ms.
- 10,000 ms.

The runner also uses this setting for leader-dispatch, leader-header and first-body-chunk waits (and follower waits, though this design has no followers). It is therefore a per-wait timeout parameter, not one single end-to-end deadline. The summarizer records header arrival and the exact failure reason separately; leader-dispatch or header timeouts are not misreported as first-chunk timeouts. Interpretation of a body-chunk deadline effect requires conditioning on successful dispatch, origin arrival and header observation.

## 4. Design and workload

- 4 chunk sizes × 4 timeout arms = 16 cells.
- 10 attempts per cell = 160 scheduled attempts.
- 10 randomized-order blocks, each containing all 16 cells once.
- A seeded base permutation with cyclic block rotations ensures every cell appears in a different execution position in every block.
- One scenario execution per cell per block; no trial pooling across cells.
- One pinned Varnish/controlled-origin topology per workflow run.
- No packet capture is required for this phase; runner/origin JSONL and recipient analysis are retained.
- All incomplete attempts remain in the scheduled denominator.

The 5,000 ms arm is deliberately repeated within the same blocked campaign, so timeout arms are compared under the same workflow environment rather than only against historical runs.

## 5. Recorded outcomes

For every attempt the summarizer records:

1. Analysis-report validity.
2. Whether leader response headers were observed.
3. Whether `leader_first_chunk_observed` crossed the T2 barrier.
4. Whether `schedule_observation_failed` occurred and its exact reason.
5. Whether `response_chunk_observed` occurred after the timeout event, and the same-runner-process UTC event-time difference.
6. Whether the origin recorded its first-chunk flush event.
7. Block, execution position, scenario, size and timeout arm.

Report validity, header observation and T2 barrier completion are separate outcomes. The analysis must not count an incomplete attempt as a correctness pass or failure.

## 6. Interpretation rules

- If longer windows reduce first-body-chunk timeouts while header-observation rates remain stable, this supports deadline sensitivity of the runner-visible T2 barrier in this fixture.
- If header-observation rates change, the result is a combined header/first-chunk observation-window effect; do not attribute it solely to body delivery.
- If longer windows do not improve completion, the five-second deadline alone is not a sufficient explanation.
- If origin first-chunk events are absent, classify the attempt as an origin/gate observation issue rather than a client-read delay.
- Do not infer Varnish internal waiter registration, fetch state, buffering, TCP receive-queue state or a product defect from these observations.
- Do not select a "best" timeout as a product recommendation; the treatment is a measurement diagnostic.
- The 10 repetitions per cell are a diagnostic sample, not a universal reliability estimate.

## 7. Reproduction

Generate and validate the matrix:

```bash
python v5/research/phase-17/generate_timeout_matrix.py \
  --output-dir v5/research/phase-17/artifacts/generated

while IFS= read -r scenario; do
  cargo run --quiet --manifest-path v5/runner-rust/Cargo.toml -- validate --scenario "$scenario"
done < <(find v5/research/phase-17/artifacts/generated -maxdepth 1 -name 'P17_*.example.yaml' | sort)
```

The GitHub Actions workflow executes the 10 blocks against the pinned Varnish adapter and uploads the generated scenario snapshots, block-order files, raw events, analysis reports, runtime logs and summary.

## 8. Exit criteria

Phase 17 is complete only when:
- all 16 generated scenarios validate;
- all 10 block-order manifests are present;
- the campaign preserves all 160 attempt directories or explicitly records setup failure;
- the summarizer reconciles 160 scheduled attempt rows with zero missing-evidence integrity errors;
- per-cell valid/incomplete and header/first-chunk timeout counts are published;
- artifact identity and workflow provenance are recorded.

A green workflow by itself is not a research finding. Both same-commit workflow artifacts have now been independently inspected; the execution audit records the per-cell outcomes, late stream observations, artifact hashes and bounded interpretation. The manuscript should use that audit and must not claim a general timeout remedy.
