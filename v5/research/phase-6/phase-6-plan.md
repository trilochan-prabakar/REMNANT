# REMNANT V5 — Phase 6: Advanced Proxy Integrations

**Status:** In progress — integration design and target selection recorded. Runtime validation is pending.
**Branch:** `research/v5-phase-6-advanced-proxies`
**Baseline:** Phase 5 engineering/integration exit on `research/v5-progressive-validation-audit`.

## Objective

Expand the V5 proxy comparison from the initial NGINX, Squid and Trickster families to the two frozen extended targets:

1. **Varnish Cache** — busy objects and per-object waiting lists.
2. **Apache Traffic Server (ATS)** — read-while-writer, open-read-retry and cache write-lock retry behavior.

These mechanisms are related but not interchangeable. The experiment matrix and oracle remain unchanged unless a separately reviewed research decision is recorded.

## Target selection and pinning

- **Varnish Cache 9.1.0 (LTS)** is the initial target. The upstream release page lists 9.1.0 as the supported LTS release. Runtime image tag, architecture and immutable digest must be captured from the actual CI pull before a campaign; do not assume a tag is immutable.
- **Apache Traffic Server 10.2.1** is the initial target, based on the upstream release tag. The exact container image and digest must be verified by the integration workflow before validation.
- A target upgrade is a new adapter validation, not a silent tag bump.

## Research model

### Varnish

The adapter will preserve built-in VCL safeguards unless a treatment explicitly tests a documented policy variant. It will record the VCL snapshot and relevant runtime parameters. Varnish's busy-object waiting list is the coordination mechanism; uncacheable/Hit-For-Miss and pass paths must not be misreported as coalesced reuse. Capture VSL transaction records and client-visible response bytes/timing. Native VSL correlation is graded only to the strength actually demonstrated; request grouping or one backend fetch alone is not grade-A proof of waiter attachment.

### Apache Traffic Server

The adapter will explicitly separate:
- read-while-writer enablement;
- background-fill settings needed for read-while-writer;
- open-read-retry delay/count;
- open-write-fail action and cache write-lock retry behavior.

The baseline configuration will use explicit, version-pinned settings. Read-while-writer is only eligible after ATS has processed response headers and determined that the response can be cached; it is not assumed to attach at the same point as Varnish or Squid. Capture transaction logs/statistics, origin events and recipient chunk observations. If stronger native attachment evidence requires a plugin, it will be an isolated, version-matched instrumentation component and must not alter cache eligibility or response delivery.

## Phase work packages

1. **P6.1 — Source-backed design:** record versions, mechanism boundaries, cacheability behavior, phase hypotheses, observability and unsupported cases.
2. **P6.2 — Reproducible adapter environments:** isolated Compose topology, loopback-only proxy/control ports, health/readiness, cold-cache reset and pinned config snapshots.
3. **P6.3 — Smoke and negative controls:** route/byte checks, cache bypass, private/no-store, Authorization and Vary controls. Smoke tests are not coalescing evidence.
4. **P6.4 — Pilot experiments:** single-recipient, homogeneous eligible, heterogeneous/ineligible and progressive-delivery cases where supported; use the existing Go origin, Rust scheduler and Python oracle.
5. **P6.5 — Evidence and instrumentation:** parse native logs, correlate by experiment/trial/request identifiers where available, assign evidence grades conservatively, preserve raw events and hashes.
6. **P6.6 — CI and closeout:** config validation, adapter tests, bounded pilot workflow, artifact upload, independent artifact audit, capability registry update and phase closeout.

## Acceptance criteria

Each adapter must have:
- an exact version and captured immutable image digest for the validated platform;
- a reproducible Compose topology and configuration snapshot;
- startup, readiness, reset and stop procedures;
- smoke tests and explicit negative controls;
- a proxy-specific phase-support table;
- native log/stat parsing or an explicit C/U evidence limitation;
- at least five valid pilot repetitions for each claimed primary capability;
- deterministic-oracle reports and recipient-level result artifacts;
- preserved invalid, unsupported, timeout and inconclusive outcomes;
- CI coverage and a source/artifact provenance manifest.

A green workflow means the workflow completed; it does not convert unsupported or timed-out schedule cells into passing experiments. No universal vulnerability or attachment claim may be inferred from one configuration.

## Safety and compatibility

- Synthetic principals, tenants and credential profiles only.
- Proxy listeners and origin control APIs bind to loopback; backend/control networks remain isolated.
- Never log raw Authorization, Cookie, passwords or tokens.
- Do not change V1–V4 code, tests, schemas, workflows or release artifacts.
- Do not modify the frozen E01–E10 scenario semantics in this phase.
- Keep Phase 5's 39 unobserved general T1/T2 schedule cells and mixed-eligibility E10 follow-on research visible; adding two adapters does not close those cells automatically.

## Source references

- ATS cache basics / read-while-writer / open-read-retry: https://docs.trafficserver.apache.org/admin-guide/configuration/cache-basics.en.html
- ATS records configuration: https://docs.trafficserver.apache.org/admin-guide/files/records.config.en.html
- ATS plugin transaction hooks: https://docs.trafficserver.apache.org/developer-guide/plugins/hooks-and-transactions/adding-hooks.en.html
- Varnish VCL request/cache state machine and Hit-For-Miss behavior: https://www.varnish.org/docs/tutorials/varnish-configuration-language-vcl/
- Varnish built-in VCL and Authorization/Cookie bypass: https://www.varnish.org/docs/tutorials/varnish-builtin-vcl/
- Varnish busy-object waiting and grace behavior: https://www.varnish.org/docs/users-guide/vcl-grace/
- Varnish supported releases: https://www.varnish.org/releases/
- ATS release tags: https://apache.googlesource.com/trafficserver/

## Exit decision

Phase 6 closes only when both advanced adapters meet the acceptance criteria above and their evidence has been audited. If a native attachment mechanism cannot be observed without invasive instrumentation, the adapter may still close with a documented C/U limitation, provided recipient correctness and configuration behavior are independently tested.
