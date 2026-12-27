# Phase 3 — Rust Experiment Runner

**Verification:** GitHub Actions passed `cargo test --all-targets` and `cargo clippy --all-targets -- -D warnings`; formatting step passed.

## Purpose
The runner executes a frozen YAML scenario against a proxy configured to forward the V4 research response path to the Phase 2 Go origin. It schedules the leader/follower cohort, controls origin gates through the private control API, captures client-observable response streams and writes replayable evidence artifacts.

## Commands
- `remnant-runner validate --scenario <scenario.yaml>`
- `remnant-runner run --scenario <scenario.yaml> --proxy-url <proxy-base-url> --origin-control-url <private-origin-control-url> --output-dir <artifact-directory>`

Set `REMNANT_CONTROL_TOKEN` when the Go control plane requires it. No raw credentials are accepted or emitted. Credential profiles and principal labels are synthetic metadata. For Authorization test cases, the runner constructs a synthetic Bearer value from the profile label; it never accepts or persists a real token.

## Scheduling
- T0 waits for the leader's origin-arrival event, dispatches followers, then releases headers.
- T1 waits for origin arrival, releases headers, waits for leader client-side headers, dispatches followers, then releases the body.
- T2 waits for leader headers and first body chunk, dispatches followers while the later-chunk barrier is closed, then advances the shared barrier.

The runner uses oneshot signals and origin event observations for transitions. Polling the origin event endpoint is observation only; it is not a sleep-based transition. All waits and HTTP requests have configured deadlines.

## Evidence outputs
- Scenario snapshot.
- Per-trial/phase runner JSONL events using schema version 1.0.0.
- Matching origin JSONL events fetched from the Go control API and filtered by experiment ID before the origin experiment is deleted.
- Recipient results with status, response headers, body byte count, SHA-256, origin request ID and elapsed/first-chunk timing.
- Run manifest listing event files and seed metadata.

Origin and runner monotonic clocks are process-local. Preserve both streams; do not compare their monotonic values directly.

## Explicit limitations
- The runner dispatch signal means its request task is about to call the proxy. It does not prove proxy receipt or internal attachment.
- A reduced origin request count alone does not prove coalescing or correctness.
- Current Phase 3 uses a single shared origin body/chunk sequence for a cohort. Per-recipient variant generation and independent eligibility classification remain future work.
- This phase does not start, configure, reset or instrument any proxy. Proxy adapters are separate phases.
- The runner captures observations but does not decide whether reuse was permitted. The deterministic Python oracle will perform that independent classification.
- T0/T1/T2 may be inconclusive or unsupported when the proxy does not expose the required client-observable boundary before its deadline. Do not relabel that as a proxy defect.

## Resource and safety bounds
Cohorts are limited to 65 total recipients; the response capture limit is 8 MiB per recipient. The Go origin independently limits generated bodies to 4 MiB. Use private lab endpoints, synthetic content and credentials represented only by profile labels.
