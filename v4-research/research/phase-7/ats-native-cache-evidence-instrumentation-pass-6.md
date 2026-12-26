# ATS Native Cache Evidence Instrumentation — Design and Validation Gate

**Date:** 2026-12-10  
**ATS target:** 10.2.1, image `trafficserver/trafficserver:10.2.1@sha256:f39a4bce59984fe97a916e99ec15ddfa8c22cdaa7c5843aeff37526ef5d24220`  
**Branch:** `research/v5-phase-6-advanced-proxies`

## Motivation

The Phase 7 proxy source review found that ATS 10.2.1 exposes native transaction log fields that are more informative than aggregate cache metrics. The adapter previously collected `proxy.process` metrics and recipient/origin observations but did not preserve these fields as per-transaction evidence.

ATS 10.2 logging documentation defines:
- `cccs`: -1 when collapse was attempted but failed and the request went upstream; 0 when collapse was unnecessary; 1 when a collapse attempt obtained a cache hit on subsequent read attempts.
- `chm`: cache hit/miss class, including `HIT_RWW`.
- `crra` and `cwra`: cache read and write retry counts.
- `ccid` and `ctid`: client connection and transaction identifiers.
- `ckh`: effective cache-key hash.

Sources: [ATS 10.2 logging field reference](https://docs.trafficserver.apache.org/en/10.2.x/admin-guide/logging/formatting.en.html), [ATS 10.2 logging.yaml configuration](https://docs.trafficserver.apache.org/en/10.2.x/admin-guide/files/logging.yaml.en.html), [ATS 10.2 records.yaml logging configuration](https://docs.trafficserver.apache.org/en/10.2.x/admin-guide/files/records.yaml.en.html).

## Implementation

Added:
- `v5/adapters/traffic-server/logging.yaml`: custom ASCII transaction log with a fixed 12-column pipe-delimited schema.
- `v5/adapters/traffic-server/parse_cache_log.py`: parser preserving raw transaction records and emitting a machine-readable summary.
- `v5/adapters/traffic-server/test_parse_cache_log.py`: unit tests for positive collapse/RWW values, absent numeric fields, malformed row widths, and invalid integer values.
- Compose mount for the custom log configuration.
- `proxy.config.log.logging_enabled=2` in the RWW records configuration, selecting transaction logging only.
- Phase 6 workflow changes to archive and parse the raw ATS transaction log for RWW and isolated open-read-retry runs.

Logged fields: `cqtq|ccid|ctid|cqhm|chi|ckh|cccs|chm|crra|cwra|pssc|sssc`.

No Authorization, Cookie, tenant secret, or raw credential header is logged.

## Interpretation rules

| Signal | Permitted interpretation | Not permitted |
|---|---|---|
| `cccs=1` | ATS reports a collapse attempt followed by a cache hit on a subsequent read attempt | Claiming direct follower registration or a known leader/follower pairing |
| `chm=HIT_RWW` | ATS reports the response was served from a read-while-writer cache object | Claiming the body was authorized for the recipient |
| `crra`, `cwra` | Transaction-level cache retry counts | Treating retry counts as attachment counts |
| `ccid`, `ctid` | Transaction identifiers for correlation | Assuming they encode a coalescing group |

The log must be correlated with origin events, runner timestamps, recipient status and full-body digest. Correctness remains decided by the recipient oracle, not ATS cache log fields.

## Validation status

The code and workflow changes are committed. GitHub Actions run `48611737237` (Phase 6 Research Campaign) and `48611737000` (Phase 6 Adapter Smoke) were observed queued after the changes. Until those runs complete and their raw logs/artifacts are inspected, the new instrumentation is **implemented but not runtime-validated**.

Runtime acceptance:
1. ATS starts successfully with the custom `logging.yaml`.
2. The log file is created and has the expected schema.
3. Parser tests pass.
4. Both RWW and open-read-retry workflows archive nonempty raw logs and parse them without schema errors.
5. At least one treatment emits interpretable non-default native values; if fields remain unset, preserve that as a result rather than synthesizing values.
6. Compare outcomes and barrier timings against the previous uninstrumented baseline. This first run is a logging integration check, not a randomized instrumentation-overhead study.

## Research value and novelty boundary

This instrumentation is not itself a novelty claim. The research value is that it lets us compare ATS's native cache-state outcomes against per-recipient application eligibility and representation correctness, instead of relying only on origin counts and client timing.

A defensible candidate method could emerge from combining:
- proxy-native state indicators where available;
- explicit evidence grades for native state, client-visible behavior, and inferred attachment;
- recipient-specific response-body verification;
- mixed application-policy cohorts while HTTP shared-cache eligibility remains constant;
- transparent treatment of timeout/inconclusive cells.

Some components are established techniques. Our contribution, if supported after broader prior-art screening, would be the specific integrated evaluation method and evidence discipline—not the invention of request collapsing, cache logging, or tenant partitioning.

We will continue searching. If an exact prior-art match is not found after a documented search, we may pursue the candidate, but must describe it as a contribution supported by our evidence and avoid claiming absolute firstness without adequate coverage.


## First runtime validation attempt — 2026-12-10

The first post-instrumentation Phase 6 Research Campaign was run as GitHub Actions run [48612395396](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48612395396), job `149387976531`, on source revision `08d02beef5b05e656a3850b891b28a558020f283`.

Observed workflow outcomes:
- Phase 6 configuration validation: passed.
- Varnish pilot and confirmatory campaigns: passed.
- ATS read-while-writer pilot, confirmatory and schedule campaigns: recipient analysis completed, but the step failed at the native-log collection gate.
- Isolated ATS open-read-retry: skipped because the preceding ATS step failed.
- Evidence upload: passed.

The workflow emitted `ATS remnant-cache transaction log was not created`. The uploaded artifact is ID `16438060396`, SHA-256 `3f50287202743839f493562021f776072b07a4797c17940a098f4101c5a2a65d` (2,103,571 bytes; 1,281 archived files). Inspection found the ATS experiment reports and recipient evidence, but no `remnant-cache.log` or parsed native-cache summary. Therefore no runtime native-log row counts, 12-column schema checks, or native field distributions can be claimed from this run.

The failure is an instrumentation-collection failure, not an ATS correctness failure. The campaign's recipient-level reports remain separate evidence. No inference about ATS collapse or authorization behavior is drawn from the missing log.

A follow-up diagnostic change was committed as `6842af10aedff286f49de5ed5370971cca66970c`. It explicitly runs `traffic_ctl config reload` after ATS readiness, records the active logging settings, verifies the mounted configuration, and dumps ATS configuration, filesystem and container diagnostics if the custom log is still absent. This follows ATS 10.2 documentation, which specifies `traffic_ctl config reload` to apply custom `logging.yaml` changes. The follow-up workflow has not yet been executed; runtime validation remains pending.

**Current status: implemented; first runtime attempt failed at log discovery; diagnostic fix committed; not yet runtime-validated.**


## Final runtime validation — 2026-12-11

The corrected instrumentation was exercised in Phase 6 Research Campaign [run #127](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48710407020), on branch `research/v5-phase-6-advanced-proxies`, source revision `735a1d1f2aa3d32e8d8e3bd86113681878ded626`. All ten workflow steps completed successfully, including Varnish campaigns, ATS read-while-writer campaigns, isolated ATS open-read-retry, and evidence upload.

The final artifact is `remnant-v5-phase-6-research-evidence`, artifact ID `16486521016`, 2,201,495 bytes, 1,343 archived files, SHA-256 `5d0f6a249220f68beda696bfe8d5e2e1d1e05a98e9ba660c504fb4be644dd41e`.

### Raw native-log validation

Both ATS treatments contain a nonempty `remnant-cache.log`, an `effective-records.txt`, and a parsed `remnant-cache-summary.json`.

| Validation | Read-while-writer | Open-read-retry |
|---|---:|---:|
| Effective `enable_read_while_writer` | 1 | 0 |
| Effective `max_open_read_retries` | -1 | 5 |
| Effective `open_read_retry_time` | 50 | 50 |
| Effective `open_write_fail_action` | 5 | 0 |
| Parsed native transaction records | 777 | 51 |
| Raw log data rows | 777 | 51 |
| Columns per row (including header) | 12 | 12 |
| `pssc=200` rows | 777 | 51 |
| `cccs=1` rows | 0 | 0 |

The parser summary record counts exactly match the raw log data-row counts. The effective runtime record checks matched all eight expected treatment values.

Cache-mode distributions:
- Read-while-writer: `HIT_RWW=347`, `HIT_RAM=8`, `MISS=417`, `MISS_HTTP_NON_CACHE=5`.
- Open-read-retry: `HIT_RAM=25`, `MISS=26`.

The native log therefore provides direct ATS-reported `HIT_RWW` transaction classifications in the RWW treatment. It does **not** provide positive `cccs=1` collapse-success observations in either treatment. Do not claim native proof of collapse/follower attachment from this run. `HIT_RWW` remains a proxy-native cache-state indicator and does not prove application authorization or representation correctness; those remain recipient-oracle questions.

### Final acceptance result

All six runtime acceptance conditions are met for the logging integration: ATS loaded the custom configuration; raw files were created; the expected 12-column schema was present; parser summaries matched raw row counts; the two independent treatments produced nonempty native evidence; and the artifact was uploaded with a verified SHA-256 digest. The campaign is a logging integration and treatment-validation run, not a randomized measurement of instrumentation overhead.

**Final status: implemented, runtime-validated, and archived.** This closes the Phase 6 ATS native logging instrumentation task. It does not upgrade the broader REMNANT novelty claim or close the remaining Phase 5/Phase 7 research questions.
