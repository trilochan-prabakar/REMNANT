# QUIC-BOUND V5

**Research title:** Deterministic, Cross-Implementation Evaluation of HTTP/3 Connection Coalescing and Multi-Tenant Routing Isolation.

QUIC-BOUND is an additive, isolated V5 research project in REMNANT. It evaluates whether real cross-origin HTTP/3 connection reuse preserves tenant isolation across a request-routing path. It does not assume that connection reuse is itself a vulnerability.

## Status

- Project identity and research question: established.
- Repository isolation: branch `research/v5-quic-bound`, based on the immutable `v4.0.0` release commit.
- Phase 0: evidence-validation prototype specification in progress.
- No browser experiment or security result has yet been claimed.

## Research outcomes

The deterministic oracle has exactly three primary outcomes:

- `SAFE`: sufficient positive evidence proves correct tenant delivery and verifies the connection behavior required by the scenario.
- `UNSAFE`: independent evidence proves that a request reached an unintended tenant backend.
- `INCONCLUSIVE`: required evidence is missing, contradictory, ambiguous, or insufficient.

The oracle is authoritative. Optional ML may help prioritize or explain patterns, but cannot override an oracle decision.

## Isolation

All QUIC-BOUND work belongs under `v5-quic-bound/` on `research/v5-quic-bound`. The branch starts at REMNANT `v4.0.0` commit `6aa8cb1dc8165ba3c30119b833501063aa44fd15`, not current `main`, which already contains a separate legacy `v5/` research line. V1–V4, current `main`, and open PRs #19/#20 are out of scope and must remain untouched.

## Phase 0

The first milestone is a controlled two-origin HTTP/3 lab that correlates browser session/stream evidence, decrypted packet evidence, proxy routing decisions, backend receipt, and response identity. See [Phase 0 prototype specification](research/phase-0-prototype.md) and the [normalized evidence event schema](schemas/evidence-event.schema.json).

No Phase 0 acceptance criterion is considered met until an actual clean-run artifact demonstrates it.
