# Phase 6 — Initial Adapter Smoke Audit

**Date:** 2026-12-10  
**Workflow:** [REMNANT V5 Phase 6 Adapter Smoke, run 48557117849](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48557117849)  
**Validated commit:** `3da1fdeea0080d397f3181a2f8b9628b2c495ca7`  
**Result:** Successful route smoke for both proxy adapters.

## Checks completed

| Check | Result |
|---|---|
| Varnish Compose configuration validation | Passed |
| ATS Compose configuration validation | Passed |
| Varnish container startup | Passed |
| Varnish origin health endpoint | Passed |
| Varnish proxy route / response smoke | Passed |
| ATS container startup | Passed |
| ATS origin health endpoint | Passed |
| ATS proxy route / response smoke | Passed |
| ATS logs captured and uploaded | Passed |
| Varnish and ATS teardown | Passed |

The workflow job completed with conclusion `success`; all steps completed successfully.

## Artifact provenance

- Artifact: `remnant-v5-phase-6-adapter-smoke-logs`
- Artifact ID: `16409159306`
- SHA-256: `c5f85c8fb4daea117a771425bfabb043972979038e819c997fe2b8b4d2fbc1b6`
- Downloaded and independently inspected archive: one `docker-compose.log` file (287 bytes).
- Log confirms ATS records parsing completed, `records.yaml` finished loading, and the controlled origin started on data port 8088 and control port 8089.

## Evidence interpretation

This is **integration / route-smoke evidence only**. It establishes that the tested Compose configurations started and that requests traversed each proxy to the controlled origin successfully.

It does not establish:
- cache hit/miss correctness across scenarios;
- coalescing or waiter attachment;
- per-recipient eligibility enforcement;
- Varnish busy-object behavior under concurrent load;
- ATS read-while-writer or open-read-retry behavior;
- progressive T1/T2 support;
- immutable runtime image digests.

The initial workflow artifact did not capture Varnish logs or image provenance. A follow-up workflow revision now captures both proxies' logs, container image IDs, repository digests and platform metadata before teardown. Those values must be obtained from a subsequent successful run before pinning runtime provenance.

## Next validation sequence

1. Re-run the updated workflow and audit the captured image provenance.
2. Freeze the actual tested image digests and runtime versions.
3. Add cache-policy smoke controls: explicit cacheable response, private/no-store, Authorization, Cookie and Vary.
4. Add cold-cache reset and repeatable origin event correlation.
5. Only then begin bounded concurrent-recipient pilot tests and proxy-specific log analysis.

No research coalescing claim is made from this smoke run.
