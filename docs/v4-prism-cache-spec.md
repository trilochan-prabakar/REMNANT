# REMNANT V4 — PRISM-Cache Research and Engineering Specification

**Status:** Approved engineering baseline  
**Project:** REMNANT V4  
**System name:** PRISM-Cache  
**Research title:** Automated Phase-Aware Testing of Principal Isolation in HTTP Request Coalescing  
**Development branch:** `remnant-v4-development`

## 1. Purpose and scope

PRISM-Cache is a controlled, black-box-first research framework for evaluating whether HTTP request-coalescing implementations preserve principal isolation when concurrent requests have different identities, authorization outcomes, request attributes, and authentication states.

The project investigates the interaction of:

1. Response-affecting identity dimensions.
2. Request-coalescing admission and observable lifecycle phases.
3. Authentication-helper and credential state transitions.
4. Per-request authorization and response eligibility.
5. Follower response delivery.
6. Reproducible evidence and cross-architecture comparison.

PRISM-Cache is a research test harness for systems the operator owns or is authorized to test. It is not an unrestricted internet scanner, a production proxy, or an authorization provider.

## 2. Relationship to REMNANT V3

V3 already provides HTTP cache diagnostics, validated sequential HTTP scenarios, bounded concurrency across independent read-only scenarios, a four-condition cached cross-identity disclosure oracle, Varnish integration, SQLite evidence, and run comparison.

V4 must not reimplement or claim those capabilities as new contributions.

The key distinction is that V3 does not provide deterministic coordination of multiple principals participating in the same in-flight request-coalescing operation. V3's `run_many` runs separate scenarios concurrently; steps within an individual scenario execute sequentially.

V4 therefore adds a dedicated concurrency and coalescing experiment model. It may reuse proven design patterns from V3 (strict configuration validation, bounded execution, secret redaction, body-free evidence, transactional storage, and explicit indeterminate outcomes), but V3 source files, tests, evidence schemas, and report contracts remain unchanged.

V4 implementation belongs under `src/remnant/v4/` with V4-specific tests, docs, fixtures, and evidence. V3 remains available as a stable prior generation.

## 3. Problem statement

HTTP intermediaries may consolidate concurrent requests for an equivalent resource into one upstream operation. A request becomes the leader and later requests may become followers. Depending on the implementation, followers may wait for the leader, receive its response, re-evaluate a cache entry, or follow another implementation-specific path.

When requests represent different principals, unsafe coalescing or incorrect authorization-state handling can disclose a principal-specific response to another requester. The risk is not limited to the cache key: authentication, coalescing admission, response-sharing eligibility, and follower delivery may occur at different points in the request lifecycle.

Authentication helpers and credential state introduce further transitions: authentication can be fresh, cached, delayed, failed, expired, or revoked while a coalesced operation is in progress.

**Problem statement:** There is a need for an automated, reproducible methodology that discovers response-affecting request identity dimensions, coordinates concurrent requests at observable coalescing lifecycle events, exercises authentication-state transitions, and evaluates authorization and response isolation independently for every participating request.

The methodology must distinguish safe sharing, independent upstream execution, follower re-lookup/revalidation, unsafe cross-principal disclosure, and inconclusive observations. It must not infer an internal implementation detail solely from external behavior.

## 4. Research gap and contribution

### 4.1 Established capabilities (not claimed as novel)

Prior art already includes HTTP request coalescing, authenticated request deduplication, cross-user leakage, cache-key discovery, cache-poisoning tests, deterministic concurrency tests, cache response eligibility rules, and stale authorization replay.

The Skipper GHSA-9hwf-c47m-j4pg advisory is especially close prior art: it documents a deterministic two-user cold-miss singleflight race, a barrier that holds the leader until the waiter joins, differing Authorization credentials, and disclosure of a private/no-store response. Therefore none of the following is novel by itself: a leader/follower model, deterministic barriers, cross-user cold-miss disclosure, or bypass of private/no-store at the coalesced serve path.

REMNANT V3 already implements cache diagnostics and a cross-identity cached-disclosure oracle. Other advisories document shared-cache Set-Cookie leakage and Vary/identity handling failures. Squid documents collapsed forwarding and authentication-result caching; Trickster documents basic and progressive collapsed forwarding plus explicit refusal conditions.

PRISM-Cache must not claim any of these individual mechanisms as new. The candidate contribution is the integrated research harness described below. The final 7 December 2026 prior-art/source review found no exact end-to-end equivalent in the reviewed sources, but this is a provisional research-artifact distinction, not proof of universal novelty. The current implementation does not perform real-proxy authentication-state transitions or progressive-streaming lifecycle experiments; those are not part of the completed evidence.

### 4.2 Proposed contribution

The candidate contribution is an integrated, architecture-aware evaluation methodology that combines:

- Differential discovery of response-affecting identity dimensions.
- Controlled placement of authentication-state changes around supported request-coalescing lifecycle events.
- Per-recipient authorization and response-sharing eligibility oracles for leaders and followers.
- A controlled synthetic state transition after follower admission and before the leader's origin authorization.
- Cross-architecture black-box evidence for the specific private/no-store cross-principal and sequential-reuse controls actually executed.
- Reproducible evidence linking synthetic schedules, authentication decisions, origin observations, and each recipient's outcome.

The implementation boundary is important: the synthetic runner currently exercises a specific transition checkpoint, not a full transition matrix across every lifecycle phase. The official real-proxy adapters expose client response completion only; the matrix uses static Authorization values and does not instrument follower admission for unmodified proxy targets. Trickster progressive streaming is documented by the upstream project but is not enabled in the current matrix. Deterministic barriers, cache-key discovery, response-difference probing, and cross-user cold-miss disclosure are established prior art, not contributions.

### 4.3 Research questions

- **RQ1 — Identity discovery:** Can differential probing identify request attributes that affect response identity and principal isolation beyond URL/method-only testing?
- **RQ2 — Phase scheduling:** Does event-driven scheduling improve reproducibility and supported-phase coverage compared with uncontrolled concurrent request generation?
- **RQ3 — Authentication transitions:** In the controlled synthetic coalescer, can a credential/result-state transition after follower admission and before origin authorization expose a recipient-isolation failure that a static-authentication run would not expose?
- **RQ4 — Architecture comparison:** Do different coalescing architectures exhibit different isolation outcomes and observable request patterns under equivalent experimental conditions?
- **RQ5 — Evidence quality:** Can combined request schedules, authentication events, origin logs, response canaries, and proxy observations support reliable behavioral classification?

### 4.4 Hypotheses

- **H1:** Identity-dimension probing identifies relevant response differences and isolation failures missed by URL/method-only probes.
- **H2:** Event-driven barriers yield more reproducible supported-phase coverage than timing-only concurrency.
- **H3:** Transition-aware authentication tests expose additional failures compared with static authentication.
- **H4:** Architectures differ measurably in isolation outcomes and observable coalescing behavior.
- **H5:** Combining independent evidence sources reduces unsupported or ambiguous classifications compared with response-only checks.

## 5. Threat model and assumptions

### Assets
- Principal-specific response bodies and headers.
- Authentication decisions and credential validity.
- Tenant and session boundaries.
- Response integrity and authorization semantics.

### Adversary
A controlled test client can use multiple valid test identities, vary request attributes, coordinate concurrent arrivals, and cause configured credential expiration/revocation. It cannot modify the proxy implementation, origin implementation, or authentication helper except through explicitly provided lab controls.

### Trust boundaries
- Client-to-proxy.
- Proxy-to-origin.
- Proxy-to-authentication helper.
- Leader-to-follower response sharing.
- Experiment controller-to-lab control plane.

### Assumptions
- All principals and credentials are synthetic.
- The origin provides known authorization decisions and principal-specific canaries.
- Authentication policy defines the semantics of expiry, revocation, and in-flight operations.
- Proxy versions and configurations are recorded.
- Only controlled, authorized targets are tested.
- Black-box observations may not reveal internal leader/follower state; the framework records uncertainty rather than inventing it.

### Out of scope
Production scanning, TLS cryptographic attacks, arbitrary authentication-provider compromise, request smuggling/desynchronization, browser cache testing, and claims that a negative test proves universal absence of vulnerabilities.

## 6. Security invariants and oracle model

Each request is evaluated against its own principal and the configured policy.

- **I1 — Per-request authorization:** every delivered response must be permitted for the requesting principal under the experiment's declared authorization semantics.
- **I2 — No unauthorized cross-principal disclosure:** principal-specific data must not be delivered to a different principal unless the policy explicitly authorizes sharing.
- **I3 — No implicit leader authority inheritance:** follower participation must not by itself transfer the leader's authorization decision to the follower.
- **I4 — Authentication-state correctness:** credential validity and authentication-result cache validity are tracked separately; expiry/revocation outcomes follow the declared policy.
- **I5 — Response eligibility:** status, body, relevant headers, Set-Cookie, Cache-Control, Vary, and other configured response dimensions are evaluated for each recipient.
- **I6 — Evidence-backed classification:** every finding is traceable to evidence. Missing or contradictory evidence yields INCONCLUSIVE.

Oracle outcomes:

- `SAFE`: all required observations support policy-compliant behavior.
- `UNSAFE`: evidence establishes an unauthorized response or policy violation.
- `INCONCLUSIVE`: observations are incomplete, phase is unsupported, or policy semantics do not determine an expected result.

Identical response bodies or a single upstream fetch are not sufficient to establish a vulnerability. Public or explicitly shared responses may legitimately be shared.

## 7. Architecture

### A. Experiment controller
Loads validated configuration, assigns experiment/run/request IDs, orchestrates lifecycle, enforces deadlines, and records environment metadata.

### B. Controlled origin
Provides principal-specific canaries, per-principal authorization, request/event logs, configurable delays, streaming responses, and explicit synchronization barriers. Control endpoints are isolated from client-facing routes.

### C. Identity-dimension discovery
Varies one request attribute at a time, then selected combinations. Initial dimensions include Authorization, Cookie, tenant headers, custom identity headers, query parameters, Host, method, Accept, Accept-Language, and Content-Type. Results describe observed response effects and isolation outcomes; they do not automatically declare a cache key.

### D. Deterministic scheduler
Coordinates leader/follower attempts using explicit events and barriers. Candidate observations include leader accepted, upstream request observed, response headers emitted, response body chunk emitted, response completion, stale revalidation, and background refresh. A phase is supported only when the adapter can establish it with evidence. Arbitrary sleeps are not accepted as proof of phase arrival.

### E. Authentication-state controller
Models fresh success, cached success, delayed result, failure, expired credential, and revoked credential. It separately records credential validity and authentication-result cache state. Transitions can be triggered before admission, while a leader is in flight, before follower delivery, and at other supported event boundaries.

### F. Proxy adapters
Initial targets: Squid 7.x, Skipper, and Trickster. Apache HttpComponents is optional as a contrasting request-coordination architecture. Adapters expose a common orchestration contract while documenting implementation-specific capabilities and unsupported phases. No assumption is made that all targets implement identical coalescing semantics.

### G. Security oracle
Evaluates every leader and follower independently using expected policy decision, credential state, canary ownership, response status/body/headers, origin events, authentication events, and proxy observations. It distinguishes response sharing from independent execution and returns SAFE, UNSAFE, or INCONCLUSIVE.

### H. Evidence and reporting
Stores validated configuration, software versions, event timeline, exact logical schedule, authentication decisions, origin logs, proxy observations, response metadata/digests, oracle results, reproduction steps, and integrity hashes. Raw evidence is kept separate from generated summaries. Secrets and raw credentials are never persisted.

## 8. Module responsibilities and interfaces

V4 package layout:

```text
src/remnant/v4/
  core/             controller, experiment, config, lifecycle
  identity/         dimensions, differential probes, discovery
  scheduler/        barriers, phases, event timeline
  authentication/   credentials, state machine, helper controller
  adapters/         capability contract and proxy-specific adapters
  origin/           controlled server, canaries, logs, streaming
  oracle/           authorization, response eligibility, isolation
  evidence/         events, collector, storage, integrity
  reporting/        metrics, JSON/HTML reports
  cli/              command entry point
```

Adapter contract (conceptual):

```python
class ProxyAdapter:
    async def start(self): ...
    async def stop(self): ...
    async def reset(self): ...
    async def configure(self, config): ...
    async def send_request(self, request): ...
    async def collect_observations(self): ...
    async def health_check(self): ...
    def supported_phases(self): ...
```

The contract describes externally controllable/observable behavior. It must not fabricate internal implementation visibility.

## 9. Experimental matrix

### Identity dimensions
Authorization principal, Cookie/session, tenant header, custom identity header, query parameter, Host, HTTP method, Accept, Accept-Language, Content-Type, and configurable custom attributes.

### Observable lifecycle phases
Before leader forwarding; after upstream observation; after response headers; during body streaming; before response completion; after completion; stale revalidation; background refresh/stale-while-revalidate. Unsupported phases are recorded as unsupported, not failed.

### Authentication states
Fresh, cached, delayed, failed, expired, revoked.

### Controlled fault models
- Missing identity dimension in a synthetic flight key.
- Missing follower authorization check.
- Reuse of leader authentication state.
- Incorrect Vary handling.
- Unsafe Set-Cookie propagation.

Fault injection is confined to synthetic fixtures or controlled test builds, never silently applied to real targets.

### Current implementation and evidence boundary — final review, 7 December 2026
The matrix above describes the intended research space, not a claim that every cell has been implemented or tested. Current evidence covers:
- Synthetic resource-only versus principal/resource coalescing, deterministic follower admission, and one controlled authentication-state transition point before origin authorization.
- Synthetic differential response fingerprints and pairwise 2x2 identity interactions. These show response-affecting behavior only; they do not reveal internal proxy cache-key membership.
- Per-recipient canary/header isolation decisions and body-free evidence.
- A five-trial-per-target private/no-store black-box matrix for selected pinned proxy releases, plus separate sequential reuse controls for selected targets.

Current evidence does not cover:
- Real-proxy authentication-state transitions.
- Proxy-internal response-header/body-streaming/stale-revalidation/background-refresh phase instrumentation on official targets. The official adapters currently report response completion only.
- Trickster Progressive Collapsed Forwarding. The current Trickster matrix configuration does not enable its progressive mode.
- A 30-trial real-proxy campaign or a full lifecycle-by-authentication-state Cartesian matrix.
- Independent second-operator reproduction.

For uninstrumented real targets, the 250 ms overlap window is an opportunity for overlap, not proof of follower admission. Keep INCONCLUSIVE outcomes as such.

### Baseline and regression experiments
- Safe public response sharing (negative control).
- Independent authenticated requests.
- Known Skipper GHSA-9hwf-c47m-j4pg reproduction against a verified affected release and patched release.
- Squid coalescing/authorization experiments.
- Trickster collapsed/progressive forwarding experiments where supported.
- V3 stale-cache replay and cross-identity scenarios retained as regression context, not relabeled as V4 coalescing coverage.

### Test selection
Use baseline tests, pairwise interaction coverage, then targeted high-risk combinations. Full Cartesian expansion is not required initially. Exploratory cases run at least 3 times; preliminary stability at least 10; important final findings target 30 valid repetitions where practical. Report actual valid repetitions and failures.

## 10. Evaluation metrics

- Detection rate over injected faults with known ground truth.
- False-positive rate over safe negative controls.
- Precision, recall, and F1 for labeled fault-injection cases.
- Supported phase coverage.
- Authentication-state coverage.
- Identity-dimension discovery coverage.
- Reproducibility: fraction of valid repeated runs with matching classifications.
- Evidence completeness: required evidence fields present / required fields.
- Upstream fetch count and observed sharing behavior.
- Median and P95 experiment duration.
- CPU, memory, and framework overhead.
- Adapter-specific unsupported-phase rate.

Metrics must disclose denominators, excluded/invalid runs, and confidence intervals where appropriate. A cache HIT or one upstream fetch is never itself a security finding.

## 11. Repository and compatibility plan

- Repository: `trilochan-prabakar/REMNANT`.
- V3 baseline: `main`, release 3.0.0.
- V4 development: `remnant-v4-development`, branched from `main`.
- V4 code: `src/remnant/v4/`.
- V4 tests: `tests/v4/` (or dedicated V4-prefixed test modules if pytest layout requires).
- V4 docs: `docs/v4-*.md`.
- V4 fixtures: `examples/v4/` or `lab/v4/`.
- V4 results: ignored local output by default; committed only when explicitly curated and sanitized.
- V1/V2/V3 source, tests, evidence schemas, examples, and report contracts remain unchanged.
- The project version remains 3.0.0 on main. Version 4.0.0 is set only on the V4 development branch when the release plan is ready.

## 12. Technology stack

- Python 3.12+ (match existing repository baseline).
- asyncio and HTTPX for asynchronous coordination and clients.
- FastAPI/Uvicorn for controlled origin and helper services.
- PyYAML for strict experiment configuration.
- SQLite for transactional structured evidence.
- JSONL for append-only raw event streams.
- pytest and pytest-asyncio for testing.
- Hypothesis for bounded property-based testing.
- Docker Compose for isolated proxy/origin/helper labs.
- pandas for offline evaluation and analysis.
- Jinja2 for standalone HTML reports.

New dependencies must be justified and pinned or bounded consistently with the existing project.


## 13. Phased implementation roadmap

### Phase 0 — Repository foundation
Create the V4 branch, record the V3/V4 boundary, add V4 docs and package skeleton, validate packaging, and prove V3 regression tests remain unchanged. Implemented; branch/CI verification recorded separately.

### Phase 1 — Controlled origin and event model
Implement principal canaries, authorization decisions, request IDs, event logging, delays, streaming, and barriers. Implemented; CI passed on the verified baseline.

### Phase 2 — Authentication controller
Implement six authentication states and explicit transitions. Test credential validity separately from cached authentication results. Implemented; CI passed on the verified baseline.

### Phase 3 — Scheduler and synthetic coalescer
Implement leader/follower orchestration, barrier release, deadlines, cancellation, and event timelines. Initial implementation complete; synthetic tests pass. Adapter-observable phase scheduling remains distinct and is not inferred from synthetic barriers.

### Phase 4 — Recipient oracle
Build safe and deliberately faulty synthetic modes. Validate SAFE/UNSAFE/INCONCLUSIVE classification, per-principal body/header canaries, and fault models. Initial implementation complete; CI passed on the verified baseline.

### Phase 5 — Durable evidence and CLI
Persist event and recipient-decision evidence in a V4-only transactional SQLite store; verify both hash chains; provide demo, validate-config, list, verify, and export commands. Initial implementation complete. Hash chains are not an external signature or immutable trust anchor.

### Phase 6 — Identity discovery and adapter contract
Implement one-factor-at-a-time response-dimension discovery and a common capability-aware adapter interface. Document which observations are real and which phases remain unsupported. Initial implementation added; expanded interaction discovery remains pending.

### Phase 7 — Squid 7.8 adapter
An isolated Squid 7.8 source-build fixture and loopback-only black-box test are implemented. The build verifies the upstream source archive SHA-256. CI must validate the image build, configuration, and response behavior. Test `collapsed_forwarding`, cacheability, and the documented request-header-to-response-header merge window. Record exact image digest and `squid -v` output. The Squid v7 directive is unavailable in v8. Do not treat origin barriers as proof of internal follower admission.

### Phase 8 — Skipper 0.28.36 / 0.28.37 security regression
A version-pinned black-box regression harness is implemented for the published GHSA-9hwf-c47m-j4pg vulnerable/patched pair. CI must reproduce at least one cross-principal canary mismatch on v0.28.36 and classify all v0.28.37 trials SAFE. The upstream advisory metadata says affected through v0.28.36 and patched in v0.28.37; its description body also includes an inconsistent older range through v0.27.33. The merged fix is PR #4344, merge commit `dbf1338b8f9c5e8459418606aff3d8c4ea96f519`. The v0.28.37 tag adds `poc_ghsa-9hwf-c47m-j4pg_test.go` and changes the coalesced waiter path to independently fetch when an unstoreable response cannot be proven identity-equivalent. Treat this as a known-vulnerability regression, never as a new REMNANT finding.

### Phase 9 — Trickster 2.2.0 adapter
A version-pinned black-box integration is implemented using the generic `reverseproxycache` / ObjectProxyCache path, not the time-series DeltaProxyCache engine. The harness tests cross-principal separation and same-principal coalescing. CI must verify the tagged v2.2.0 Authorization-aware key derivation, shareability rules, and Vary waiter checks. Declare internal singleflight admission unsupported to the black-box adapter unless reliable instrumentation is added.

### Phase 10 — Interaction discovery and experimental orchestration
**Initial implementation:** selected pairwise identity probing now supports a 2×2 factorial design with response fingerprints and conditional-effect comparison. This is an initial interaction-discovery primitive only; it does not establish cache-key membership or principal isolation.

**Remaining acceptance work:** integrate selected identity combinations with phase/authentication interaction schedules, negative controls, and controlled fault injection. Include public sharing, private/no-store, Vary, Set-Cookie, and stale/revalidation controls where the target supports them. Validate each supported condition with repeated trials and per-recipient oracle evidence.

### Phase 11 — Evaluation
Run repeated experiments, ablations, cross-architecture comparisons, statistical summaries, and limitation analysis. Use the declared repetition policy and report invalid/excluded runs, denominators, confidence intervals, and unsupported phases.

### Phase 12 — Release and publication package
Finalize documentation, sanitized evidence, reproducibility scripts, V4 release version, research paper, and public demonstration.

Every phase has an acceptance test and is not considered complete until its tests and evidence are reviewed. Phase labels describe engineering sequencing; they do not imply novelty.


## 14. Ablation study

Compare:
- A: basic concurrent requests.
- B: A + identity-dimension discovery.
- C: B + deterministic phase scheduling.
- D: C + authentication-state transitions.
- E: complete PRISM-Cache with per-request oracle and evidence correlation.

Measure incremental detection, reproducibility, coverage, evidence completeness, and overhead. Ablations must use the same targets, fault models, and repetition policy.

## 15. Expected outputs

1. Working PRISM-Cache framework.
2. Controlled origin/authentication/coalescing laboratory.
3. Squid, Skipper, and Trickster adapters with documented capability matrices.
4. Reproducible known-vulnerability regression.
5. Synthetic fault-injection suite and negative controls.
6. Raw event evidence and machine-readable findings.
7. Quantitative cross-architecture and ablation evaluation.
8. Technical documentation and reproducibility instructions.
9. Publication-quality research paper with explicit limitations.

## 16. Acceptance and research-integrity rules

- No absolute worldwide novelty claims.
- No claim that a feature is novel merely because it is combined with other features.
- No unsupported inference about internal proxy state.
- No finding based solely on identical bodies, cache HIT, or upstream fetch count.
- No mixing proxy implementation defects with unsafe origin/cache policy.
- No result without a reproducible configuration and evidence trail.
- No regression or modification of V1/V2/V3 contracts.
- If experiments reveal overlap or a false assumption, refine the methodology and document the change rather than hiding it.

**V4 engineering objective:** provide reproducible, policy-grounded synthetic multi-principal coalescing/authentication-state experiments, per-recipient evidence, and a carefully bounded black-box comparison of selected proxy releases. Claims about real-proxy lifecycle/authentication behavior or progressive streaming require separate future experiments.
