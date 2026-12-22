# Phase 16 — Per-attempt Varnish T2 runner/TCP chronology audit

**Status:** Completed — offline reconciliation of two Phase 14 TCP artifacts  
**Date:** 2026-12-22  
**Branch:** `research/v5-phase-6-advanced-proxies`

## 1. Objective

Phase 14's aggregate summaries showed TCP segment payload observations on the monitored backend and client-facing tuples even in attempts where the Rust runner did not cross its client-visible T2 first-chunk barrier. This phase reconciles each attempt's runner/origin event files with the TCP metadata, and checks whether the runner records body-stream events before or after its barrier timeout.

No proxy, origin or runner behavior was changed. No new experiment was launched.

## 2. Inputs and reproducibility

The same reconciler was run against both successful Phase 14 artifacts:

| Execution | Workflow run | Artifact ID | Artifact ZIP SHA-256 |
|---|---:|---:|---|
| Earlier successful execution | [51088385451](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51088385451) | 17561345592 | `83b73573fecd21d3ec5b21e45e48066ab97c362a84e8d4e7811e6f1bc409e78b` |
| Latest PR-triggered execution | [51091107808](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51091107808) | 17561109319 | `c50d4b1922635f7f19d2e8d737b0cdf296cfbb4f18fe4e7a7d23e4c0ae35b3b5` |

The new [attempt-level reconciler](reconcile_tcp_attempts.py) was executed against both extracted archives. Each invocation produced 120 attempt records, one for each of 30 blocks × four chunk-size scenarios, and reported zero integrity errors.

Example:

```bash
python v5/research/phase-16/reconcile_tcp_attempts.py \
  --root /path/to/extracted-phase14-artifact \
  --out /path/to/reconciliation-output
```

Outputs:
- `phase16-attempt-tcp-reconciliation.tsv`: one row per attempt.
- `phase16-attempt-tcp-summary.json`: per-size and per-timeout reconciliation.

## 3. Attempt-level findings

| Metric | Earlier run #25 | Latest PR-triggered run |
|---|---:|---:|
| Scheduled attempts | 120 | 120 |
| Barrier timeouts | 15 | 39 |
| Attempts with TCP segment payload observed from published port 8084 | 119/120 | 120/120 |
| Timeout attempts with port 8084 segment payload observed | 15/15 | 39/39 |
| Timeout attempts with a runner `response_chunk_observed` event after timeout | 13/15 | 35/39 |
| Timeout attempts with `leader_first_chunk_observed` | 0/15 | 0/39 |

For the timeout attempts that did emit a `response_chunk_observed` event, the event was recorded **after** `schedule_observation_failed` in the same runner-process event clock:

| Execution | Late response-chunk events | Delay after timeout (min / median / max) |
|---|---:|---:|
| Earlier run #25 | 13 | 1.269 / 1.411 / 1.714 ms |
| Latest PR-triggered run | 35 | 1.186 / 1.344 / 1.686 ms |

The four latest-run timeout attempts without a response-chunk event and the two earlier-run equivalents remain incomplete. None of the timed-out attempts emitted `leader_first_chunk_observed`; a late body-stream read does not retroactively satisfy the T2 barrier.

The runner source confirms the event semantics: the T2 path waits on a one-shot signal from the leader response stream. `capture_request` emits `response_chunk_observed` and sends that signal only after `stream.next()` yields bytes. The timeout path emits `schedule_observation_failed` when the configured follower-observation deadline expires. Therefore, the event ordering above means the first body-stream read was not available to the T2 coordinator before its deadline in those attempts.

## 4. What the TCP metadata does and does not establish

The reconciler separates three observed source-port groups:
- `8088`: origin/backend-facing TCP tuple.
- `80`: Varnish container-side response tuple.
- `8084`: published Varnish listener/client-facing response tuple.

In the latest run, every attempt window contained at least one TCP segment with nonzero `tcp.len` from each of these source-port groups. The earlier run had one 8 KiB attempt without such observations.

This is **TCP segment payload metadata**, not decoded HTTP response-body evidence. The retained TSV contains timestamps, addresses, ports, TCP sequence/acknowledgment values, segment lengths and flags, but no packet payload bytes or HTTP body parsing. A nonzero TCP segment may contain HTTP headers, transfer framing or body bytes. The capture host clock was not independently calibrated against the runner/origin process clocks; cross-source sub-millisecond timestamp deltas are therefore exploratory and are not used for causal timing claims.

Consequently:
- Port 8084 observations do not prove that the first response-body chunk reached the runner application before the timeout.
- The runner event ordering is direct evidence that its body stream yielded bytes after the T2 barrier had already failed.
- Neither source establishes Varnish's internal buffering, flush, fetch or waiter state.
- No product defect or universal size threshold is inferred.

## 5. Interpretation

Across two executions, the same pattern recurs: a subset of 8/16/24 KiB attempts misses the five-second client-observation barrier, while 32 KiB attempts complete in these captured runs. In most timed-out attempts, the runner records body-stream bytes roughly 1.2–1.7 ms after the timeout event. This narrows the observation: the incomplete reports are not simply missing event files; the stream reader often yields bytes just after the coordinator's deadline.

This is consistent with a boundary interaction between response delivery and the five-second observation timeout, but the present evidence does not identify why the response stream becomes readable at that point. Packet metadata cannot distinguish response headers from body bytes, and the event logs do not expose socket-readiness or HTTP framing internals.

## 6. Next diagnostic

The next experiment should isolate the runner's five-second T2 observation deadline from the proxy's delivery behavior. Freeze the same image, VCL, topology, chunk variants and origin gates; randomize timeout arms within blocks; record the configured deadline, socket/stream readiness, each body-stream yield and the exact timeout event. Add a safe protocol-level indicator that distinguishes response headers/framing from body bytes without retaining raw packet payloads.

Treat any longer-timeout arm as a separate diagnostic protocol, not as a replacement for the existing five-second Phase 12–14 results. Preserve both arms and all incomplete attempts. Do not claim a Varnish internal mechanism unless direct native evidence is obtained.
