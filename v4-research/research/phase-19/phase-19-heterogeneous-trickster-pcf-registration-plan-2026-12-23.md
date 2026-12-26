# REMNANT V5 — Phase 19: Heterogeneous Trickster PCF Registration Confirmation

**Status:** Complete — see [execution and evidence audit](phase-19-execution-and-evidence-audit-2026-12-23.md).
**Parent state:** Phase 18 remains complete and closed.
**Target:** Pinned Trickster 2.2.0 Progressive Collapse Forwarding (PCF), using the existing research-only observational instrumentation.
**Research question:** Under the existing E10 T2 schedules, which recipients are registered with the same native PCF session before the origin releases later chunks, and do recipient-level outcomes remain policy- and representation-correct?

## 1. Why this phase exists

The repository already contains valid five-trial E10 mixed-eligibility and all-ineligible Trickster Progressive T2 pilot cells. It also contains grade-A evidence that the instrumented Trickster overlay observes `ProgressiveCollapseForwarder.AddClient` at the call site. However, those two evidence sets are not joined: the direct registration evidence was collected only for a homogeneous T2 positive-control cohort.

Phase 19 closes that evidence gap. It does not repeat Phase 18, reopen Phase 7, or claim a new proxy vulnerability. It tests whether native registration evidence agrees with the heterogeneous recipient oracle in the same controlled runs.

## 2. Frozen scenario inputs

Reuse, without silently changing their semantics:

- `v5/research/phase-1/examples/E10-mixed-eligibility-progressive-t2.example.yaml`
- `v5/research/phase-1/examples/E10-all-ineligible-progressive-t2.example.yaml`
- `v5/adapters/trickster/trickster-progressive.yaml`
- `v5/adapters/trickster-instrumented/compose.yaml`

The existing progressive configuration partitions cache/flight keys using experiment ID and tenant, principal, policy, credential and language context. Record the exact effective config and scenario hashes for every run. If instrumentation correlation requires a code change, it must not alter the proxy's cache, eligibility, registration, buffering or response-write decisions.

## 3. Arms and repetitions

Run two cohort strata separately:

1. **Mixed:** leader in tenant A; one same-tenant eligible follower in tenant A; one cross-tenant ineligible follower in tenant B.
2. **All-ineligible:** leader in tenant A; cross-tenant followers in tenants B and C.

For each stratum, collect five complete instrumented repetitions and five complete uninstrumented repetitions, with fresh proxy/origin state between trials. Preserve the two arms as separate strata; do not pool recipients as independent trials. Use identical scenario schedules within each matched stratum and record seeds and order.

If the runner or current scenario contract cannot express a clean reset or repeat schedule, stop and document the limitation rather than weakening the acceptance gate.

## 4. Required observations

For each instrumented trial retain:

- Provenance manifest: upstream source commit/tag, instrumentation overlay hash, local image ID, builder/runtime image digests, scenario/config hashes.
- Complete runner and origin JSONL, recipient result rows and deterministic analysis report.
- Structured PCF lifecycle events: session creation, every AddClient registration and session-copy completion.
- Correlation by experiment ID, request ID, recipient ID and flight-key hash.
- Client-observable T2 barrier and origin later-chunk gate-release timestamps.

A follower registration counts only when its own recipient/request identifiers are present in a `pcf_client_registered` event, the event maps to the same PCF flight/session as the leader, and it precedes the later-chunk gate release.

## 5. Predeclared expected observations

| Cohort | Follower | Expected recipient outcome | Expected native registration |
|---|---|---|---|
| Mixed | Same-tenant | `correct_reuse` | Registered with leader's PCF session |
| Mixed | Cross-tenant | `correct_partition` | Not registered with leader's PCF session |
| All-ineligible | Tenant B | `correct_partition` | Not registered with leader's PCF session |
| All-ineligible | Tenant C | `correct_partition` | Not registered with leader's PCF session |

Leader outcomes remain whatever the deterministic oracle records; do not force them into a follower classification.

These are expectations for the pinned configuration and tested schedules, not universal Trickster behavior. A missing registration is not by itself proof of why a recipient was excluded. A registration proves AddClient registration only, not full stream delivery.

## 6. Acceptance gates

A cohort arm is valid only if:

1. All five scheduled trials produce complete raw runner and origin evidence.
2. All recipient rows are valid and the analysis report is independently reproducible.
3. Each leader and follower is uniquely correlated by request/recipient identifiers.
4. T2 is established by the client-observed first-body-chunk barrier, not a sleep or inferred origin state.
5. The required follower registration/non-registration pattern is observed in every valid instrumented trial, or every deviation is retained and explicitly investigated rather than discarded.
6. Every recipient passes the deterministic status, headers, chunk order, full-body digest, completion and eligibility oracle.
7. Instrumented and uninstrumented arms have equivalent recipient outcome classifications for the same cohort schedule.
8. Instrumentation remains observational. Latency differences are descriptive unless a randomized paired design and resource measurements are separately justified.
9. Failed, partial, timeout and invalid trials remain in the audit; no selective deletion or reclassification.

If the five-trial pilot reveals a meaningful discrepancy, do not immediately scale to 30 repetitions. First inspect the raw event sequence, pinned source call path and configuration, then amend the protocol transparently.

## 7. Claims permitted and prohibited

Permitted, if supported by audited artifacts:

- Direct evidence that a named synthetic recipient was registered through the pinned PCF AddClient call site in a specific run.
- Direct evidence that a follower did or did not share the leader's observed PCF flight hash under the tested configuration.
- Separate recipient-level correctness findings for the tested mixed and all-ineligible T2 cohorts.

Prohibited:

- Equating AddClient registration with complete response delivery.
- Inferring registration from origin request counts, cache HITs, shared IDs, response similarity or timing.
- Generalizing the result to other Trickster releases, configurations, proxies, T0/T1, or production deployments.
- Calling the absence of registration a product vulnerability or proving a particular internal refusal reason without direct evidence.

## 8. Execution sequence

1. Extend the instrumented workflow to run the two frozen heterogeneous scenarios, not just the homogeneous positive control.
2. Extend the verifier to validate cohort-specific recipient outcomes and native registration expectations without hard-coded homogeneous counts.
3. Add unit/fixture tests for mixed and all-ineligible event correlation, including missing, duplicate, late and wrong-flight registration events.
4. Run the instrumented and uninstrumented five-trial arms for each cohort.
5. Download and independently inspect the complete artifacts, recompute hashes and summaries, and audit every trial.
6. Update the capability registry, evidence index and manuscript only after the artifacts pass independent review.

## 9. Stop conditions

Stop without claiming a result if the pinned instrumentation changes proxy behavior, event identifiers cannot be reliably mapped to recipient requests, the T2 barrier is not client-observed, or the runner cannot preserve complete raw evidence. Any such outcome is a limitation/failure record, not a correctness pass.

## 10. Phase boundary

Phase 19 is a focused evidence-joining phase. It does not reopen Phase 18. Phase 19 closes only when the heterogeneous registration experiment and its independent artifact audit are complete, or when a documented technical boundary makes the experiment invalid or unsupported.
