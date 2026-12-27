# REMNANT V4 Research — Testing and Acceptance

A successful compile is not evidence that the methodology is correct. Test component contracts and evaluate full experiments against an independent oracle.

## Phase 1 specification checks
- JSON schemas parse and validate against Draft 2020-12.
- YAML registry and E01–E10 matrix parse.
- Each experiment defines purpose, context, response, phase, expected result and controls.
- Capabilities are labelled documented/candidate/unverified/unsupported.
- No unverified capability is marked implemented.
- V4 boundaries are explicit.

## Go origin acceptance
Deterministic header/chunk gates; unique request/response IDs; event ordering; correct flush; bounded bodies; cancellation/abort events; secret-safe logs; health/gate endpoints; unit and loopback integration tests.

## Rust runner acceptance
Deterministic cohorts; T0/T1/T2 semantics; no sleep-based synchronization; explicit deadlines/cancellation; streaming capture; request/recipient correlation; schema validation; replay from scenario/seed; bounded concurrency/memory; tests for late/missing/duplicated/cancelled participants.

## Python analysis acceptance
Table-driven oracle tests; independent body/hash/header/provenance/completion checks; unknown handling; separate recipient outcome and trial validity; evidence-grade propagation; tested statistical calculations; machine- and human-readable reports.

## Proxy adapter acceptance
Pinned version/image digest; config snapshot; startup/readiness/reset/stop; streaming contract; native evidence parser tests; tested capability claims; unsupported-phase negative tests; no assumption that one origin request proves attachment.

## Integration acceptance
For each proxy/scenario: isolated origin/proxy; version/config verification; isolated cache state; single-recipient, homogeneous and heterogeneous controls; origin/client/proxy capture; evidence grading; independent oracle; repetitions; preserve invalid/inconclusive trials; artifact manifest verification.

## Regression
Every confirmed failure becomes a minimized regression with failing seed and exact config. Do not relabel configuration-induced failures as implementation defects or discard inconclusive trials.

## Statistical protocol
- Pilot: at least 5 trials per primary configuration.
- Initial research baseline: 30 independent trials per primary matrix cell.
- Zero failures in 30 does not establish absence of rare defects.
- If a failure occurs, predeclare a confirmation campaign (target 100 trials or justified sample size).
- Wilson/exact binomial intervals for proportions; median/IQR and suitable bootstrap intervals for latency.
- Randomize proxy/scenario order where practical; record seed.
- Report invalid, unsupported and inconclusive trials separately.

A phase exits only when implementation matches specification, tests pass, docs/examples update, relevant CI is green, provenance is recorded and commit is verified. Phase 1 is specification-only and requires schema/YAML validation and consistency review, not application code.
- Runner event envelopes must not assign attachment grade A to client-side dispatch/response observations. Without proxy-internal or stable correlated native evidence, attachment grade remains U; shared origin IDs/timing may support C only after independent correlation analysis.
- Scenario validation must support a single-recipient baseline with an empty follower list, as well as homogeneous and heterogeneous cohorts.
