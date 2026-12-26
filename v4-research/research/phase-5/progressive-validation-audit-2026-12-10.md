# REMNANT V5 — Audit of Strict Progressive Validation Run

**Audit date:** 2026-12-10  
**Workflow:** [REMNANT V5 Progressive Validation #58](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48548896425)  
**Source revision:** `c0476a9854494057f9b689d664bfb0ab710444af`  
**Artifact:** [remnant-v5-progressive-validation](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48548896425/artifacts/16407878334)  
**Artifact SHA-256:** `08ccd98441272eb5e5f4415b66d18e9a35d679227e89b2ecac3d9d37e503fbe8`

## Executive result

The GitHub Actions workflow completed with a successful CI conclusion, but **the strict progressive schedule campaign produced zero counted experimental trials**.

The uploaded artifact contains 39 `schedule-status.json` records:

| Adapter/mode | T1 schedule cells | T2 schedule cells | Total cells | Counted trials |
|---|---:|---:|---:|---:|
| NGINX | 10 | 3 | 13 | 0 |
| Trickster Basic | 10 | 3 | 13 | 0 |
| Trickster Progressive | 10 | 3 | 13 | 0 |
| **Total** | **30** | **9** | **39** | **0** |

Every status is `observational_schedule_timeout`. T1 cells timed out waiting for the leader's client-visible response headers before the body gate could be released. T2 cells timed out waiting for the required client-visible response headers and/or first body chunk before later chunks could be released. Every status records `trial_results_counted: 0`.

Therefore, the green workflow means that the code/tests/scenario validation ran and the workflow successfully classified and preserved these observational timeouts. It does **not** mean that the 39 schedule cells passed, nor that the proxies failed a response-correctness assertion.

## Direct artifact observations

### T1

For the inspected Trickster Progressive T1 trace:

- The origin recorded `origin_headers_sent` and `origin_headers_flushed`.
- The runner recorded leader `request_dispatched`.
- The runner did not record `response_headers_observed` before the five-second observation deadline.
- The runner then recorded `schedule_observation_failed`, aborted the experiment and cancelled the origin request.

This proves that the origin-side header flush occurred, but the client-side header barrier was not reached in that run.

### T2

For the inspected Trickster Progressive T2 trace:

- The origin recorded `origin_headers_flushed`.
- The origin recorded `origin_chunk_sent` for chunk 1.
- The runner did not record the leader's client-visible first response chunk before the five-second observation deadline.
- The runner aborted and the origin recorded cancellation while waiting at the later-chunk gate.

This proves that the origin emitted the first chunk, but does not prove that the proxy delivered that chunk to the client.

### Proxy log effects

The Trickster Progressive logs include `pcf upstream copy failed` with `unexpected EOF`, followed by an HTTP handler abort/panic trace. These occur at the same time as the runner's five-second timeout and cancellation. They are therefore consistent with a downstream cancellation interrupting the upstream copy. They must not be treated as independent evidence of a PCF defect without a run in which the runner does not cancel the request.

## Interpretation by adapter

- **NGINX:** Its adapter README explicitly describes the current configuration as buffered and makes no T1/T2 progressive follower-streaming claim. These timeout outcomes are consistent with the documented scope; NGINX should remain a T0/cache-lock candidate unless a separately justified streaming configuration is introduced and tested.
- **Trickster Basic:** Its documented behavior is to waitlist followers until the cache object is populated. It is not a progressive stream control. T1/T2 client-visible early response barriers are not an appropriate positive capability expectation for Basic mode.
- **Trickster Progressive:** This is the unresolved priority. Its configuration explicitly selects `collapsed_forwarding: progressive`, yet the strict T1/T2 runner did not observe client-visible headers/first chunk. The present artifact does not tell us whether this is a Trickster behavior/configuration issue, an origin/proxy interaction, a runner observation problem, or another experimental setup defect.

## What this run does and does not establish

**Established:**
1. The scenario definitions and runner/oracle validation steps completed successfully in this workflow.
2. The strict T1/T2 schedule gates were not reached for any of the 39 cells.
3. The artifact preserved origin and runner event traces and schedule-timeout classifications.
4. The runner cancellation can cause upstream-copy EOF errors in the proxy logs.

**Not established:**
1. Any T1/T2 recipient correctness outcome; no trial results were counted.
2. Any positive or negative T1/T2 capability conclusion for any proxy mode.
3. Whether Trickster Progressive can deliver headers/first chunk before the later origin gate under a corrected, non-cancelling diagnostic setup.
4. Any native PCF follower-attachment claim from this uninstrumented workflow.

## Required next actions

1. **Do not increase the five-second timeout as the first fix.** The body/chunk gate is intentionally held until the client observation arrives; if the proxy buffers until that gate is released, a longer timeout only makes the deadlock last longer.
2. Build a minimal, isolated Trickster Progressive diagnostic with one leader, one controlled origin response, and no follower dispatch. Verify client-visible header and first-chunk timing while the origin's later-chunk gate is held.
3. Run a paired pass-through/no-cache control and a cache-enabled Progressive treatment. Keep the origin response, chunk sequence, image digest and runner identical. This isolates origin-to-proxy/client streaming from PCF follower attachment.
4. Capture Trickster access/debug logs and native instrumentation events with request/experiment correlation. Do not infer PCF attachment from origin request counts or shared origin IDs.
5. Only after the leader's client-visible first-chunk barrier is reproducible, add followers and require native `AddClient` registration before releasing the later-chunk gate.
6. Keep NGINX and Trickster Basic outside the strict progressive acceptance set unless their tested configurations are explicitly changed to support the required client-visible barriers. Do not weaken the frozen T1/T2 acceptance criteria to make the workflow green.
7. Update the capability registry and V5 README only after the diagnostic evidence is reviewed.

## Status

**Phase 5 remains in progress.** The December 10 workflow is a useful diagnostic artifact, not a successful T1/T2 experiment campaign. The next engineering target is the isolated Trickster Progressive leader-streaming diagnostic.


## Follow-up source inspection — Trickster v2.2.0 buffering boundary

Inspection of the pinned upstream Trickster v2.2.0 source identifies a concrete explanation to test for the Progressive T2 timeout:

- `handlePCF` prepares the downstream response writer and registers clients through `ProgressiveCollapseForwarder.AddClient`.
- `AddClient` writes each available PCF block to the supplied writer but does not itself call `Flush`.
- The leader's first origin chunk in the original T2 fixture was only about 56 bytes. That small write can remain in the downstream Go HTTP response buffer while the origin is deliberately blocked before the next chunk. The runner consequently cannot observe the first chunk and cannot release the later-chunk gate.
- The `unexpected EOF` / handler-abort logs are emitted after the runner's five-second deadline cancels the held origin response. They remain a secondary cancellation effect, not independent proof of a PCF defect.

Pinned source locations:
- [Trickster object proxy cache PCF path](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/objectproxycache.go#L441-L545)
- [PCF AddClient](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/progressive_collapse_forwarder.go#L94-L127)
- [Response writer preparation](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/httpproxy.go#L218-L239)

A separate T1 boundary is also visible in the same code path: `PrepareResponseWriter` calls `WriteHeader` but does not explicitly flush the downstream writer; `AddClient` waits for body data before writing. With the origin body fully held, there may be no downstream write to commit the headers. Therefore T1's header-before-any-body barrier is not currently treated as an executable positive capability for this pinned adapter. We do not weaken T1 semantics or relabel it as T2.

## Revised diagnostic gate

A new controlled scenario, `progressive-t2-large-first-chunk.example.yaml`, uses an 8 KiB first origin chunk and retains the later-chunk gates. This is deliberately larger than the downstream Go HTTP response writer buffer, so the leader and then followers can make client-visible progress without releasing later origin chunks.

The native Trickster instrumentation workflow is narrowed to this strict T2 experiment. It still requires five repetitions, 15 valid recipient records, ten correct follower reuses, two follower-specific `AddClient` registrations per repetition on the same flight hash before the later-chunk gate release, and clean PCF copy completion. No acceptance threshold has been relaxed; the test now uses a fixture that can expose the intended streaming boundary.

**Current status:** this is a diagnostic hypothesis supported by source inspection, not yet a successful T2 result. The new workflow must pass and its artifact must be independently audited before the capability registry or research claims are updated.


## Follow-up audit — strict T2 diagnostic result (2026-12-10)

The new instrumented T2 workflow has completed and its artifact was downloaded and independently inspected.

- Workflow: [REMNANT V5 Trickster PCF Instrumentation #48551784238](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784238)
- Artifact: [remnant-v5-trickster-pcf-instrumented #16409770077](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784238/artifacts/16409770077)
- Artifact SHA-256: `0ce7d9d9e5bddee4aaf21280ac2741e01fb62211af4cee8fc87ee5acc458e41f`
- Source revision: `a26c5071397ddc9295ec28aef45a73359f46e8aa`

### Result

**The homogeneous T2 diagnostic passed all five repetitions.**

- 15/15 recipient records were valid and complete.
- The deterministic oracle classified ten follower rows as `correct_reuse`; the five leader rows were `inconclusive` by design.
- Five PCF sessions were created.
- Fifteen native client registrations were observed at the instrumented `ProgressiveCollapseForwarder.AddClient` call site: one leader and two followers per trial.
- In all five repetitions, both follower registrations used the same flight hash as the leader and occurred before the later-chunk gate release.
- Five PCF copy-finished events were recorded.
- The verifier accepted the artifact without relaxing any of the existing checks.

The native event is direct evidence (grade A) that each follower writer was registered with the active PCF session. It is not by itself proof that every byte of every downstream response was delivered successfully. The separate recipient-level oracle verifies complete responses and matching body hashes, but its internal attachment inference from shared origin correlation remains grade C. Keep these two evidence statements separate.

### Relationship to the earlier 39-cell schedule artifact

The general progressive-validation workflow [#48551784141](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784141), artifact [#16408971597](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784141/artifacts/16408971597), SHA-256 `951ae9afdf27f4fd81ffd88b6fe2f5e2e492b2770386436850cca774fc70e632`, still contains 39 `observational_schedule_timeout` cells and zero counted trials. That result is not overwritten by the successful diagnostic. The successful T2 result is specific to the separate 8 KiB first-chunk homogeneous fixture and the instrumented Trickster v2.2.0 path.

### Final capability boundary

- T2: demonstrated for the homogeneous diagnostic fixture, five repetitions, with direct native follower registration and clean PCF copy completion.
- T1: remains a pinned Trickster v2.2.0 PCF header-before-body boundary.
- E10 mixed-eligibility T1/T2: not established by this homogeneous T2 diagnostic.
- NGINX, Trickster Basic, and Squid schedule timeouts remain observational/unsupported outcomes under their tested configurations; they are not counted as correctness failures.

This follow-up supersedes the earlier statement in this file that the new T2 diagnostic had not yet passed. See [Phase 5 closeout](phase-5-closeout-2026-12-10.md) for the overall adapter-integration exit decision.
