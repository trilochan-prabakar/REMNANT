# REMNANT V5 — Research and Implementation

**Status:** Phase 1 specification committed; Phase 2 Go controlled origin implemented; race-enabled CI, coverage and static analysis passed.

Candidate: Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing.

## Phase 1 — Research specification
See [architecture](research/phase-1/01-architecture.md), [research specification](research/phase-1/02-research-specification.md), [proxy capability registry](research/phase-1/03-proxy-capability-registry.yaml), [experiment matrix](research/phase-1/04-experiment-matrix.yaml), [testing and acceptance](research/phase-1/05-testing-and-acceptance.md), [reproducibility plan](research/phase-1/06-reproducibility-and-paper.md), and [decision register](research/phase-1/07-decision-register.md).

## Phase 2 — Go controlled origin
Implementation: [v5/origin-go](origin-go/README.md). Includes a controlled data plane, separate control plane, header/body/chunk gates, shared release barriers, bounded configuration, synthetic correlation identifiers, structured schema-versioned events, optional JSONL persistence, tests, and a dedicated GitHub Actions workflow.

## Language boundaries
| Language | Component | Responsibility |
|---|---|---|
| Go | Controlled origin | Response gates, chunk streaming, origin events |
| Rust | Experiment runner | Concurrent clients, phase scheduler, synchronization, streaming capture, replay |
| Python | Analysis | Deterministic recipient oracle, statistics, reports |

Initial proxy integrations: NGINX, Squid and Trickster. Extended targets: Varnish and Apache Traffic Server. Three deep integrations are the initial release floor; five are the expanded target.

V5 is a controlled research harness, not an unrestricted scanner, production proxy or authorization provider. Use synthetic identities/data and isolated, explicitly authorized lab systems. V1–V4 remain preserved and unchanged.
