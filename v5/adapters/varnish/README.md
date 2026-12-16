# REMNANT V5 — Varnish Adapter

## Phase 6 target

- Initial target: **Varnish Cache 9.1.0 (LTS)**.
- Mechanism under test: busy objects and per-object waiting lists.
- Evidence sources: VSL transaction records, backend/origin events, Varnish counters, client response bytes and chunk timestamps.
- Pinned image: `varnish:9.1.0@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff` (linux/amd64).
- Runtime revision observed: `ffd36e9db9a1ec2bf6637deda180a87d40a13d0f`.
- Controlled-origin local image ID is recorded separately in the [runtime provenance audit](../../research/phase-6/runtime-provenance-audit-2026-12-10.md).

## Mechanism notes

Varnish creates a busy object during a cache miss; concurrent requests for that object may wait on its waiting list. The built-in VCL also records uncacheable decisions using Hit-For-Miss behavior to avoid putting uncacheable requests on a waiting list and serializing them. Requests with Authorization or Cookie headers are passed by the built-in VCL unless custom VCL changes that behavior.

The adapter uses a documented, explicit VCL treatment for synthetic Authorization profiles: it records only a boolean marker, removes the synthetic Authorization value before forwarding, and permits shared storage only when the response explicitly carries `public`, `s-maxage`, or `must-revalidate`. This overrides Varnish's default request-side Authorization bypass so the backend response can be checked against RFC 9111 §3.5. It does not strip Cookie, override TTL, ignore `private`/`no-store`, or remove Vary. The treatment is a VCL-specific research configuration and is hashed in campaign provenance.

## Planned phase observations

- T0: primary busy-object candidate while the leader fetch is held.
- T1: candidate only where the exact Varnish build/configuration still has a busy object and the response has not completed.
- T2: candidate progressive-delivery schedule; do not assume followers receive a partial object simply because they are waiting on a busy object.
- Non-cacheable/Hit-For-Miss and pass paths: explicit negative controls, not successful reuse.

These are hypotheses until measured with the V5 runner and deterministic recipient oracle.

## Acceptance and evidence

Before campaign use, this adapter must add:
- version-pinned Compose topology and captured platform digest;
- VCL snapshot and explicit backend/cache configuration;
- loopback-only listener and isolated origin control plane;
- health, smoke, cold-cache reset and stop procedures;
- VSL extraction/correlation with parser tests;
- single-recipient, homogeneous and heterogeneous controls;
- T0/T1/T2 support declarations based on observed behavior;
- artifact provenance and at least five valid pilot repetitions for each claimed capability.

A single backend fetch or shared VSL timestamp is not direct proof of waiter attachment. Evidence grades remain C/U unless a stable, correlated native event establishes the narrow attachment fact.

## Safety

Use synthetic identities and response canaries. Do not log raw credentials or cookies. Do not expose the listener or Varnish management interface beyond the isolated lab.

## Sources

- https://www.varnish.org/docs/tutorials/varnish-configuration-language-vcl/
- https://www.varnish.org/docs/tutorials/varnish-builtin-vcl/
- https://www.varnish.org/docs/users-guide/vcl-grace/
- https://www.varnish.org/releases/

**Status:** Runtime smoke, immutable image provenance, five-repetition pilot matrix, 100-repetition T0 confirmatory controls and T1 schedule completed. T1 homogeneous schedule produced 10/10 follower `correct_reuse` classifications. T2 large-first-chunk runner exited nonzero and produced no analysis report; T2 remains unvalidated. VSL/origin correlation is not direct proof of waiter attachment. See the [Phase 6 campaign closeout audit](../../research/phase-6/phase-6-closeout-audit-2026-12-10.md).
