# REMNANT V5 — Apache Traffic Server Adapter

## Phase 6 target

- Initial target: **Apache Traffic Server 10.2.1**.
- Mechanisms under test: read-while-writer, open-read-retry and cache write-lock retry behavior.
- Evidence sources: ATS transaction logs/statistics, Go-origin events, recipient response bytes and chunk timestamps, and optional version-matched plugin events.
- Runtime image and immutable digest: pending first verified CI pull. Do not assume an image tag or architecture digest.

## Mechanism notes

ATS read-while-writer allows clients to read a partially filled cache object while another transaction completes the cache write. The feature is conditional: ATS processes the full response headers and determines that the object can be cached before allowing read-while-writer. This differs from mechanisms that may coordinate requests earlier.

The documented configuration dependencies include:
- `proxy.config.cache.enable_read_while_writer`;
- `proxy.config.http.background_fill_active_timeout`;
- `proxy.config.http.background_fill_completed_threshold`;
- `proxy.config.cache.max_doc_size`.

Open-read-retry is a separate mechanism. It delays subsequent requests while checking whether the prior fetch has populated cache, then allows a separate origin request after the configured retry budget is exhausted. Open-write-fail action can further change cache write-lock contention behavior. These controls must be explicit and varied independently.

## Planned phase observations

- T0: conditional candidate; no assumption of attachment before response headers/cacheability decision.
- T1: primary read-while-writer candidate after response headers have been processed and the object is known cacheable.
- T2: candidate for progressive reads from a partially filled object, subject to fragment availability and exact configuration.
- Open-read-retry: measure its own wait/retry/origin-forwarding behavior separately from read-while-writer.

Unsupported or timed-out observations must remain distinct from correctness failures.

## Instrumentation policy

Start with standard ATS transaction logs and statistics plus origin and recipient observations. If stronger attachment evidence is needed, add a minimal version-matched plugin using documented transaction hooks. The plugin must be observational only: no request/response header mutation, no cache-key change, no hook-driven delay, and no eligibility decision. Verify instrumentation overhead against an uninstrumented control before using it for research claims.

## Acceptance and evidence

Before campaign use, this adapter must add:
- pinned ATS release/image and captured platform digest;
- reproducible records/remap configuration snapshots;
- isolated Compose topology, loopback listener and origin control plane;
- readiness, smoke, cache reset and stop procedures;
- log/stat parser tests;
- independent read-while-writer and open-read-retry treatments;
- single-recipient, homogeneous and heterogeneous controls;
- phase-support declarations grounded in actual observations;
- artifact provenance and at least five valid pilot repetitions for each claimed capability.

Origin request counts or client response timing alone do not prove native attachment. Assign evidence grades conservatively.

## Safety

Synthetic principals, tenants and credential profiles only. Never log raw Authorization, Cookie, passwords or tokens. Keep proxy and origin-control ports loopback-bound.

## Sources

- https://docs.trafficserver.apache.org/admin-guide/configuration/cache-basics.en.html
- https://docs.trafficserver.apache.org/admin-guide/files/records.config.en.html
- https://docs.trafficserver.apache.org/developer-guide/plugins/hooks-and-transactions/adding-hooks.en.html
- https://apache.googlesource.com/trafficserver/

**Status:** Design recorded; runtime integration and validation pending.
