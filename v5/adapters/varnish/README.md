# REMNANT V5 — Varnish Adapter

## Phase 6 target

- Initial target: **Varnish Cache 9.1.0 (LTS)**.
- Mechanism under test: busy objects and per-object waiting lists.
- Evidence sources: VSL transaction records, backend/origin events, Varnish counters, client response bytes and chunk timestamps.
- Runtime image tag and immutable digest: pending first verified CI pull. Do not treat a mutable tag as provenance.

## Mechanism notes

Varnish creates a busy object during a cache miss; concurrent requests for that object may wait on its waiting list. The built-in VCL also records uncacheable decisions using Hit-For-Miss behavior to avoid putting uncacheable requests on a waiting list and serializing them. Requests with Authorization or Cookie headers are passed by the built-in VCL unless custom VCL changes that behavior.

This adapter will begin with conservative built-in behavior and explicit cache policy. Any custom VCL treatment must be separate, named and captured as a distinct configuration. We will not strip Authorization/Cookie or force cacheability merely to create positive coalescing results.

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

**Status:** Design recorded; runtime integration and validation pending.
