# REMNANT V5 — Phase 6: Advanced Proxy Integrations

**Status:** Phase 6 integration and baseline research campaign exit complete; see [campaign closeout audit](phase-6-closeout-audit-2026-12-10.md). Varnish T2 remains unvalidated; ATS T1/T2 progressive reuse was not observed in the tested configuration.
**Branch:** `research/v5-phase-6-advanced-proxies`
**Baseline:** Phase 5 engineering/integration exit on `research/v5-progressive-validation-audit`.

## Objective

Expand the V5 proxy comparison from the initial NGINX, Squid and Trickster families to the two frozen extended targets:

1. **Varnish Cache** — busy objects and per-object waiting lists.
2. **Apache Traffic Server (ATS)** — read-while-writer, open-read-retry and cache write-lock retry behavior.

These mechanisms are related but not interchangeable. The experiment matrix and oracle remain unchanged unless a separately reviewed research decision is recorded.

## Target selection and pinning

- **Varnish Cache 9.1.0 (LTS)** is the initial target. The upstream release page lists 9.1.0 as supported LTS. Verified runtime: `varnish-9.1.0`, revision `ffd36e9db9a1ec2bf6637deda180a87d40a13d0f`, linux/amd64 image `varnish@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff`.
- **Apache Traffic Server 10.2.1** is the initial target, confirmed as the upstream 10.2.1 maintenance release. Verified linux/amd64 image: `trafficserver/trafficserver@sha256:f39a4bce59984fe97a916e99ec15ddfa8c22cdaa7c5843aeff37526ef5d24220`.
- A target upgrade is a new adapter validation, not a silent tag bump.

## Research model

### Varnish

The adapter records the VCL snapshot and runtime parameters. The explicit synthetic-Authorization treatment removes the synthetic credential before backend forwarding and only permits shared storage when the response carries `public`, `s-maxage`, or `must-revalidate`; private/no-store and pass paths remain negative controls. Varnish's busy-object waiting list is the coordination mechanism. Capture VSL request/backend links and client-visible response bytes/timing. VSL correlation is grade C at most: a request/backend link or one backend fetch does not prove which followers attached.

### Apache Traffic Server

The adapter will explicitly separate:
- read-while-writer enablement;
- background-fill settings needed for read-while-writer;
- open-read-retry delay/count;
- open-write-fail action and cache write-lock retry behavior.

The read-while-writer treatment sets `enable_read_while_writer=1`, required background-fill settings, `max_doc_size=0`, and `open_write_fail_action=5`; open-read-retry remains disabled in that treatment. A separate open-read-retry treatment disables read-while-writer and uses five retries at 50 ms with default write-fail behavior. Read-while-writer is only eligible after ATS has processed response headers and determined that the response can be cached; it is not assumed to attach at the same point as Varnish or Squid. Capture ATS metrics, origin events and recipient chunk observations. If stronger native attachment evidence requires a plugin, it will be an isolated, version-matched instrumentation component and must not alter cache eligibility or response delivery.

## Phase work packages

1. **P6.1 — Source-backed design:** complete. Versions, mechanism boundaries, cacheability behavior, phase hypotheses, observability and unsupported cases recorded.
2. **P6.2 — Reproducible adapter environments:** complete for initial runtime baseline. Compose topologies, loopback-only listeners, health checks, config snapshots and immutable linux/amd64 image digests verified. Campaigns use `docker compose down -v` between adapter modes for cold state.
3. **P6.3 — Smoke and negative controls:** complete. Both route smoke tests passed. Cacheability controls (private/no-store, Authorization permission variants, Vary match/mismatch) produced five-repetition pilot artifacts.
4. **P6.4 — Pilot experiments:** complete for the executed matrix. Both proxies produced 13 pilot reports (155 valid recipient rows each) and 100-repetition T0 mixed-tenant plus Vary confirmatory controls (300 valid recipient rows per control). T1/T2 schedule outcomes and their limits are recorded in the closeout audit.
5. **P6.5 — Evidence and instrumentation:** complete for baseline campaign. Varnish VSL parser and ATS cache metrics were captured; standard VSL/ATS metrics and origin correlation do not prove internal attachment. Raw artifacts, provenance and artifact SHA-256 are preserved.
6. **P6.6 — CI and closeout:** complete for integration exit. Phase 6 research, adapter smoke, Rust, Python and general pilot workflows passed. The independent campaign audit records unsupported/unvalidated schedules and follow-on research.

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

## Current evidence links

- Initial smoke workflow: https://github.com/trilochan-prabakar/REMNANT/actions/runs/48557588437
- Runtime provenance audit: [runtime-provenance-audit-2026-12-10.md](runtime-provenance-audit-2026-12-10.md)
- Phase 6 research workflow: `.github/workflows/v5-phase-6-research.yml`
- Varnish VSL parser: [parse_vsl.py](../../adapters/varnish/parse_vsl.py)
- ATS isolated open-read-retry settings: [records-open-read-retry.yaml](../../adapters/traffic-server/records-open-read-retry.yaml)

## Exit decision

Phase 6 integration exit is complete as recorded in [campaign closeout audit](phase-6-closeout-audit-2026-12-10.md). This is not a claim that every schedule passed: Varnish T2 is unvalidated because the runner exited nonzero without an analysis report, and ATS T1/T2 did not show progressive reuse in the tested configuration. Direct native attachment remains unproven. Follow-on research is explicitly listed in the audit.
