# REMNANT V4 Research — Research and Implementation

**Status:** Phases 1–4 implemented and CI-verified; NGINX, Squid, and Trickster adapter smoke workflows passed. The 30 December post-release campaigns captured five-adapter T0 tenant-canary evidence and a targeted instrumented Trickster PCF T1/T2 result (5/5 repetitions per phase). The separate 39-cell general progressive matrix remains unresolved (39 observational schedule timeouts; zero trials counted), so Phase 5 and full E01–E10 capability validation are not declared complete. Per-run image/config provenance is preserved in the campaign artifacts.

Candidate: Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing.

## Phase 1 — Research specification
See [architecture](research/phase-1/01-architecture.md), [research specification](research/phase-1/02-research-specification.md), [proxy capability registry](research/phase-1/03-proxy-capability-registry.yaml), [experiment matrix](research/phase-1/04-experiment-matrix.yaml), [testing and acceptance](research/phase-1/05-testing-and-acceptance.md), [reproducibility plan](research/phase-1/06-reproducibility-and-paper.md), and [decision register](research/phase-1/07-decision-register.md).

## Phase 2 — Go controlled origin
Implementation: [v4-research/origin-go](origin-go/README.md). CI passed race-enabled tests, coverage and go vet. Provides separate data/control listeners, header/body/chunk gates, shared release barriers, bounded configuration, synthetic correlation identifiers and structured events.

## Phase 3 — Rust experiment runner
Implementation: [v4-research/runner-rust](runner-rust/README.md). Coordinates leader/follower request cohorts, T0/T1/T2 schedules, Go-origin control operations, streaming response capture, recipient-level hashes/timing and runner event JSONL. CI tests and Clippy passed. It does not yet make eligibility/correctness classifications; those belong to the independent Python oracle.

## Phase 4 — Python analysis and deterministic oracle
Implementation: [v4-research/analysis-python](analysis-python/README.md). Consumes the scenario snapshot, recipient results and component event logs; emits per-recipient eligibility, outcome, evidence grade and an auditable rule trace. It separates protocol and application policy and does not infer internal attachment from origin request counts. Ruff and unit-test CI passed.

## Phase 5 — Proxy adapters (in progress)
Initial NGINX lab integration: [v4-research/adapters/nginx](adapters/nginx/README.md). Squid lab integration: [v4-research/adapters/squid](adapters/squid/README.md). All three integration workflows passed their Compose/configuration validation, service startup/readiness, route smoke test and teardown. Trickster basic/progressive configurations and smoke test: [v4-research/adapters/trickster](adapters/trickster/README.md); its integration workflow passed for both modes. Smoke tests establish route/configuration functionality, not safe coalescing or internal follower attachment. E01–E10 capability validation remains pending. Squid's documented collapsed-forwarding window is before the first response headers are parsed; its T0 schedule is the primary candidate, with T1/T2 outside that documented window.

## Language boundaries
| Language | Component | Responsibility |
|---|---|---|
| Go | Controlled origin | Response gates, chunk streaming, origin events |
| Rust | Experiment runner | Concurrent clients, phase scheduler, synchronization, streaming capture, replayable inputs |
| Python | Analysis | Deterministic recipient oracle, statistics, reports |

Initial proxy integrations: NGINX, Squid and Trickster. Extended targets: Varnish and Apache Traffic Server. Three deep integrations are the initial release floor; five are the expanded target.

The V4 research harness is a controlled experimental environment, not an unrestricted scanner, production proxy or authorization provider. Use synthetic identities/data and isolated, explicitly authorized lab systems. The core REMNANT V4 runtime remains separate from this research harness.


## Post-release campaign results — 2026-12-30

See the [post-release campaign addendum](research/phase-5/post-release-campaign-2026-12-30.md) for the audited workflow artifacts and their SHA-256 values. The targeted instrumented Trickster progressive PCF campaign met the T1 and T2 checks in five repetitions each. The five-adapter T0 confirmatory reports recorded 100/100 cross-tenant unauthorized reuse for the tested NGINX and default Squid configurations when tenant context was omitted from both the cache key and `Vary`; explicit-`Vary` controls partitioned all cross-tenant recipients correctly. These are configuration-specific recipient-boundary observations, not universal product vulnerability claims. The general progressive matrix remains unresolved because all 39 schedule cells timed out before the required client-visible barrier and counted zero trials.
