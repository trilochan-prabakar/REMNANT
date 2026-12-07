# V4 cumulative A–E evaluation results

**Execution date:** 7 December 2026  
**CI run:** [47785010546](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47785010546)  
**Artifact:** `prism-cache-v4-cumulative-ablation` (ID `16044206442`, 90-day retention)  
**Design:** 5 cumulative conditions × 30 repetitions = 150 trials.

## Execution integrity

- 150/150 trials valid; zero invalid trials.
- 30/30 valid trials in each condition A–E.
- 120 repeated identity probes across conditions B–E (one probe per trial; two requests per probe).
- No raw credentials or response bodies are included in the exported identity evidence.

## Results

| Condition | Valid / attempted | Mean events | Mean origin observations | Oracle result exported |
|---|---:|---:|---:|---|
| A — basic concurrent | 30/30 | 14 | 2 | No |
| B — identity discovery | 30/30 | 14 | 2 | No |
| C — phase scheduling | 30/30 | 11 | 1 | No |
| D — authentication transitions | 30/30 | 12 | 1 | No |
| E — full recipient oracle | 30/30 | 12 | 1 | Yes |

Condition E: 30 UNSAFE / 30 valid positive fault trials; TP=30, FN=0,
inconclusive-positive=0, recall=1.0, decisive coverage=1.0. Wilson 95%
interval for recall and decisive coverage: approximately [0.8865, 1.0].

## Interpretation and limitations

- This is a controlled synthetic resource-only shared-flight fault, not a benchmark of unmodified Squid, Skipper, or Trickster.
- A–D redact oracle outcomes and are not accuracy-evaluation conditions.
- The event/origin counts are descriptive instrumentation, not security outcomes.
- In E, Alice received her own canary (SAFE) and Bob received Alice's canary (UNSAFE).
- The identity probe shows only that the tested header changed the synthetic response; cache-key membership was not tested.
- Repeated trials share a process/environment and should not be treated as independent samples by default.
- The 30/30 result does not justify a general claim of 100% detection accuracy.

See [the full evaluation methodology and reporting rules](v4-evaluation.md) and the linked CI artifact for trial-level evidence.
