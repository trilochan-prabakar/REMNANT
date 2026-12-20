# REMNANT V5 — Research and Implementation

**Status:** Phases 1–5 engineering implementation completed and CI-verified. Phase 5 adapter integration and baseline capability validation are closed; see [Phase 5 closeout](research/phase-5/phase-5-closeout-2026-12-10.md). The extended E01–E10 matrix remains follow-on research, with unsupported/unobserved phase cells explicitly documented.

Candidate: Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing.

## Phase 1 — Research specification
See [architecture](research/phase-1/01-architecture.md), [research specification](research/phase-1/02-research-specification.md), [proxy capability registry](research/phase-1/03-proxy-capability-registry.yaml), [experiment matrix](research/phase-1/04-experiment-matrix.yaml), [testing and acceptance](research/phase-1/05-testing-and-acceptance.md), [reproducibility plan](research/phase-1/06-reproducibility-and-paper.md), and [decision register](research/phase-1/07-decision-register.md).

## Phase 2 — Go controlled origin
Implementation: [v5/origin-go](origin-go/README.md). CI passed race-enabled tests, coverage and go vet. Provides separate data/control listeners, header/body/chunk gates, shared release barriers, bounded configuration, synthetic correlation identifiers and structured events.

## Phase 3 — Rust experiment runner
Implementation: [v5/runner-rust](runner-rust/README.md). Coordinates leader/follower request cohorts, T0/T1/T2 schedules, Go-origin control operations, streaming response capture, recipient-level hashes/timing and runner event JSONL. CI tests and Clippy passed. It does not yet make eligibility/correctness classifications; those belong to the independent Python oracle.

## Phase 4 — Python analysis and deterministic oracle
Implementation: [v5/analysis-python](analysis-python/README.md). Consumes the scenario snapshot, recipient results and component event logs; emits per-recipient eligibility, outcome, evidence grade and an auditable rule trace. It separates protocol and application policy and does not infer internal attachment from origin request counts. Ruff and unit-test CI passed.

## Phase 5 — Proxy adapters (complete: engineering/integration exit)
Initial integrations cover NGINX 1.30.8, Squid 7.2 (default and StoreID), and Trickster 2.2.0 Basic/Progressive. Five adapter configurations produced 75 audited analysis reports and 3,775 valid recipient rows in the December 10 pilot artifact. T0 confirmatory tenant-canary findings and the native Trickster Progressive T2 registration diagnostic are documented in the [Phase 5 closeout](research/phase-5/phase-5-closeout-2026-12-10.md). The general T1/T2 schedule artifact's 39 cells were observational timeouts with zero counted trials; they are not correctness failures. NGINX remains buffered, Trickster Basic remains waitlist-oriented, Squid T1/T2 is outside its documented collapse window, and Trickster Progressive T1 remains a pinned-path boundary. The homogeneous Trickster Progressive T2 diagnostic passed five repetitions with direct PCF AddClient registration evidence. The extended E01–E10 matrix, especially mixed-eligibility E10 under T1/T2, remains follow-on research and is not claimed complete.

## Phase 6 — Advanced proxy integrations (integration exit complete)
The extended targets are Varnish Cache 9.1.0 and Apache Traffic Server 10.2.1. Both Compose environments passed route smoke tests; immutable amd64 image digests were independently captured and pinned. See the [runtime provenance audit](research/phase-6/runtime-provenance-audit-2026-12-10.md), [Phase 6 plan](research/phase-6/phase-6-plan.md), [Varnish adapter](adapters/varnish/README.md), and [ATS adapter](adapters/traffic-server/README.md). The Phase 6 campaign passed on commit `e62ab130` and its artifact was independently audited. Each proxy produced 13 pilot reports / 155 valid recipient rows and 100-repetition T0 mixed-tenant plus Vary controls (300 valid rows per control). ATS open-read-retry produced four five-repetition pilot cells / 50 valid rows. Varnish T1 showed 10/10 follower `correct_reuse`; its T2 runner exited nonzero without an analysis report. ATS T1 and T2 each produced 10/10 follower `correct_fallback`, so progressive reuse was not observed in those tested schedules. Standard VSL/ATS metrics do not prove internal attachment. See the [Phase 6 campaign closeout audit](research/phase-6/phase-6-closeout-audit-2026-12-10.md). Phase 6 integration exit is complete with these limits; the wider E01–E10 research matrix is not complete.

## Phase 7 — Per-recipient E10 cross-proxy research (bounded pilot closeout)
Phase 7 audited the E10 scenario/control suite and recipient-representation oracle, then executed cross-proxy T1/T2 pilots. Eight valid cells produced 40 valid five-trial repetitions and 120 valid recipient rows across Varnish 9.1.0, ATS 10.2.1 and Trickster Progressive 2.2.0. The tested Varnish T1 E10 mixed/all-ineligible cells classified cross-tenant reuse as `unauthorized_reuse`; ATS T1/T2 produced correct fallback/partition paths; Trickster Progressive's large-first-chunk T2 controls produced eligible reuse and ineligible partitioning. A separate instrumented homogeneous Trickster T2 diagnostic observed 10 direct PCF AddClient follower registrations before gate release (registration is not complete-stream proof). Varnish E10 T2 cells remain invalid due to leader first-chunk observation timeouts; NGINX and standard Trickster E10 schedules have explicitly classified observational timeouts. Five-trial results are pilots, not confirmatory rates. See the [Phase 7 plan](research/phase-7/phase-7-plan.md), [E10 scenario audit](research/phase-7/p7-2-e10-scenario-audit.md), [Varnish T2 diagnosis](research/phase-7/p7-3-varnish-t2-diagnosis.md), and [Phase 7 closeout/evidence audit](research/phase-7/phase-7-closeout-2026-12-10.md). Phase 7 is closed for this bounded campaign; the wider confirmatory E01–E10 matrix remains open.


## Phase 8 — Trusted identity versus client-claimed context (bounded pilot passed)

The next research workstream separates authenticated identity from client-supplied context. The optional `identity_profile` scenario section maps each synthetic credential profile to principal, tenant, plan and an opaque lab token. The Rust runner registers these mappings per trial; the Go controlled origin exposes a data-plane authentication endpoint and a protected control-plane registration endpoint; the Nginx trusted-identity adapter uses `auth_request` before cache lookup, keys on authenticated tenant and plan, and overwrites client-claimed context before forwarding to the origin. The Python oracle uses authenticated mappings for eligibility and canary expectations while preserving claimed and authenticated contexts as separate output fields.

The first differential scenario is [I03 — spoofed tenant with trusted identity](research/phase-1/examples/I03-spoofed-tenant-trusted-identity.example.yaml): both clients claim tenant A, while the follower's synthetic credential maps to tenant B. The expected result is a tenant-B representation and correct partitioning. Go/Rust/Python unit tests and a dedicated five-repetition Nginx pilot are wired into CI. The I03 five-repetition pilot passed on the pinned Nginx adapter: 10/10 recipient rows valid, 5/5 tenant-B followers correctly partitioned and matched to tenant-B body digests, 10 successful authentication decisions, and no Authorization forwarded to the protected origin. The separate invalid-credential warm-cache control returned 401 and generated no protected-origin request. Evidence artifact SHA-256: `ab0c87eeffe05f1fd2f3d80f16c4bbcf9643a1848bcee6265e805a89ba647f23`. This validates only the tested synthetic flow; the complete I01–I06 matrix, production authentication security, and direct internal follower attachment are not established. See the [experiment design](research/phase-7/trusted-identity-claim-context-experiment-design-2026-12-20.md) and [Phase 8 evidence report](research/phase-8/trusted-identity-nginx-404-root-cause-and-pilot-status-2026-12-20.md).

## Phase 9 — Differential trusted-identity matrix (planned)

Phase 9 expands the bounded Phase 8 I03/I05 pilot into a differential matrix covering honest same-tenant and cross-tenant requests, tenant and plan spoofing, invalid credentials, and an isolated claim-keyed negative control. The purpose is to test the separation of authenticated identity, client-claimed context, cache partition context and representation context under controlled, reproducible conditions. The unsafe claim-keyed arm is a synthetic lab negative control only. No implementation or result is claimed yet. See the [Phase 9 plan](research/phase-9/phase-9-plan.md).

## Language boundaries
| Language | Component | Responsibility |
|---|---|---|
| Go | Controlled origin | Response gates, chunk streaming, origin events |
| Rust | Experiment runner | Concurrent clients, phase scheduler, synchronization, streaming capture, replayable inputs |
| Python | Analysis | Deterministic recipient oracle, statistics, reports |

Initial proxy integrations: NGINX, Squid and Trickster. Extended targets: Varnish and Apache Traffic Server. Three deep integrations are the initial release floor; five are the expanded target.

V5 is a controlled research harness, not an unrestricted scanner, production proxy or authorization provider. Use synthetic identities/data and isolated, explicitly authorized lab systems. V1–V4 remain preserved and unchanged.
