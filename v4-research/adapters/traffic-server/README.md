# REMNANT V5 — Apache Traffic Server Adapter

## Phase 6 target

- Initial target: **Apache Traffic Server 10.2.1**.
- Mechanisms under test: read-while-writer, open-read-retry and cache write-lock retry behavior.
- Evidence sources: ATS transaction logs/statistics, Go-origin events, recipient response bytes and chunk timestamps, and optional version-matched plugin events.
- Pinned image: `trafficserver/trafficserver:10.2.1@sha256:f39a4bce59984fe97a916e99ec15ddfa8c22cdaa7c5843aeff37526ef5d24220` (linux/amd64).
- Runtime records configuration loaded successfully in the smoke workflow. The controlled-origin local image ID is recorded separately in the [runtime provenance audit](../../research/phase-6/runtime-provenance-audit-2026-12-10.md).

## Mechanism notes

ATS read-while-writer allows clients to read a partially filled cache object while another transaction completes the cache write. The feature is conditional: ATS processes the full response headers and determines that the object can be cached before allowing read-while-writer. This differs from mechanisms that may coordinate requests earlier.

The read-while-writer treatment uses `proxy.config.http.cache.open_write_fail_action=5` together with read-while-writer so cache write-lock contention retries cache reads. The open-read-retry mechanism is isolated in a separate Compose override with read-while-writer disabled, five cache-read retries, and a 50 ms retry interval. This prevents the two coordination mechanisms from being conflated. The documented configuration dependencies include:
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

**Status:** Runtime smoke, immutable image provenance, 13 pilot reports / 155 valid rows, 100-repetition T0 mixed-tenant and Vary confirmatory controls, T1/T2 schedules, and the isolated open-read-retry pilot completed. ATS T1 and T2 each classified all 10 follower rows as `correct_fallback` in the tested homogeneous schedules; progressive reuse was not observed. The open-read-retry treatment produced four five-repetition pilot cells / 50 valid recipient rows. ATS metrics and origin correlation do not prove internal attachment. See the [Phase 6 campaign closeout audit](../../research/phase-6/phase-6-closeout-audit-2026-12-10.md).


## Host/remap routing note

The Rust runner targets the loopback-published proxy URL directly and therefore sends the URL-derived Host header (`127.0.0.1:8083`). `remap.config` maps that exact host and port to the controlled origin. The route smoke test intentionally uses the same request shape as the experiment runner; a separate `remnant.test` Host override would mask a runner/proxy routing mismatch.


### Remap behavior

The isolated Phase 6 Compose topology uses the ATS path-only `map / http://origin:8088/` rule. ATS documents a path-only `/` map as a match-all rule; this is appropriate only in this dedicated single-origin test topology. The runner and smoke checks therefore use the proxy URL's normal Host header and do not inject `remnant.test`. See the [ATS 10.2 remap.config documentation](https://docs.trafficserver.apache.org/en/10.2.x/admin-guide/files/remap.config.en.html).


## Native cache evidence logging (Phase 7 instrumentation extension)

The adapter now mounts `logging.yaml` and enables transaction logging for the controlled ATS test instance. The custom ASCII log records:
- `cccs`: cache-collapsed connection success outcome;
- `chm`: cache hit/miss class, including `HIT_RWW`;
- `crra` / `cwra`: cache read/write retry counts;
- `ccid` / `ctid`: client connection and transaction identifiers;
- `ckh`: effective cache-key hash;
- `cqtq`, `cqhm`, `chi`, `pssc`, `sssc`: request timing/method/client address and client/origin status.

No Authorization, Cookie, or raw tenant credential headers are included. The parser at `parse_cache_log.py` preserves the per-transaction rows and reports field distributions. Unit tests cover native collapse/RWW values, missing numeric values, malformed row widths and invalid integer values.

The Phase 6 workflow archives the raw ATS log and parsed JSON summary for both read-while-writer and isolated open-read-retry runs. These are native transaction-level indicators, not direct follower-registration callbacks. In particular, `cccs=1` means ATS reports a collapse attempt followed by a cache hit on a subsequent read; it does not independently identify a leader/follower pair or prove application-level authorization.

The first runtime attempt (workflow run `48612395396`) completed the ATS recipient campaigns but failed because the custom `remnant-cache` transaction log was not found; the open-read-retry stage was consequently skipped. The uploaded artifact was inspected and contains the experiment reports but no raw ATS transaction log or parsed summary. This is an instrumentation collection failure, not a correctness failure. Commit `6842af10aedff286f49de5ed5370971cca66970c` adds an explicit `traffic_ctl config reload` after readiness and diagnostic capture for the next run. The addition remains **implemented but not yet runtime-validated**.


### Native cache logging — final runtime validation (2026-12-11)

The logging integration is now runtime-validated. Phase 6 Research Campaign [run #127](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48710407020) completed all ten steps successfully. Its artifact (`16486521016`, SHA-256 `5d0f6a249220f68beda696bfe8d5e2e1d1e05a98e9ba660c504fb4be644dd41e`) contains both raw ATS logs and parsed summaries.

- Read-while-writer: 777 raw transaction rows, all 12 columns; `HIT_RWW=347`, `HIT_RAM=8`, `MISS=417`, `MISS_HTTP_NON_CACHE=5`.
- Isolated open-read-retry: 51 raw transaction rows, all 12 columns; `HIT_RAM=25`, `MISS=26`.
- Parsed summary record counts match the raw log row counts in both treatments.
- Runtime effective records matched the intended independent configurations: RWW (`enable_read_while_writer=1`, `max_open_read_retries=-1`, `open_write_fail_action=5`) and open-read-retry (`enable_read_while_writer=0`, `max_open_read_retries=5`, `open_write_fail_action=0`); both used a 50 ms retry interval.

No `cccs=1` records were observed. The `HIT_RWW` values are ATS-native cache-state indicators, not direct follower-registration proof or evidence of recipient authorization. Recipient correctness continues to be determined by the application-level oracle.

**Status:** native logging implementation and runtime validation complete; raw evidence and parsed summaries archived in Phase 6 run #127.
