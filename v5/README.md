# REMNANT V5 — Research Specification

**Status:** Phase 1 design baseline; implementation not started.  
**Candidate:** Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing.

V5 evaluates whether HTTP proxies preserve per-recipient response eligibility, representation correctness and isolation when concurrent requests overlap.

## Phase 1 documents
- [Architecture](research/phase-1/01-architecture.md)
- [Research specification](research/phase-1/02-research-specification.md)
- [Proxy capability registry](research/phase-1/03-proxy-capability-registry.yaml)
- [E01–E10 experiment matrix](research/phase-1/04-experiment-matrix.yaml)
- [Testing and acceptance](research/phase-1/05-testing-and-acceptance.md)
- [Reproducibility and paper plan](research/phase-1/06-reproducibility-and-paper.md)
- [Decision register](research/phase-1/07-decision-register.md)
- [Schemas](research/phase-1/schemas/)

## Language boundaries
| Language | Component | Responsibility |
|---|---|---|
| Go | Controlled origin | Response gates, chunk streaming, origin events |
| Rust | Experiment runner | Concurrent clients, scheduling, synchronization, replay |
| Python | Analysis | Deterministic recipient oracle, statistics, reports |

Initial proxy integrations: NGINX, Squid and Trickster. Extended targets: Varnish and Apache Traffic Server. Three deep integrations are the initial release floor; five are the expanded target.

V5 is a controlled research harness, not an unrestricted scanner, production proxy or authorization provider. Use synthetic identities and data, local lab instances or explicitly authorized systems.

V1–V4 remain preserved. V5 is additive under this directory. This specification does not claim implementation or executed proxy experiments.
