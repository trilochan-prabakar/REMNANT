# REMNANT V5 — Phase 6 Campaign Closeout Audit

**Date:** 2026-12-10  
**Source commit:** `e62ab130b599e250304d4a0d1fd9d2c165804d8e`  
**Research workflow:** [Phase 6 campaign #38](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48575346297) — success  
**Adapter smoke:** [#48](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48575346270) — success  
**General pilot workflow:** [#172](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48575346458) — success  
**Rust runner:** [#132](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48575346234) — success  
**Python analysis:** [#124](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48575346213) — success

## Decision

**Phase 6 adapter integration and baseline research campaign exit: complete, with explicit capability limits.**

Both Varnish 9.1.0 and Apache Traffic Server 10.2.1 passed route smoke, configuration validation, and provenance capture. The campaign executed both proxies' five-repetition pilot matrices and 100-repetition T0 mixed-tenant/Vary confirmatory controls. ATS read-while-writer and isolated open-read-retry treatments also executed and produced auditable artifacts.

This closeout does not claim that every progressive schedule works, that every proxy internally attaches followers, or that the full V5 E01–E10 matrix is complete.

## Artifact identity

- Artifact: `remnant-v5-phase-6-research-evidence`
- Artifact ID: `16418922732`
- SHA-256: `02386bc98035f7e8ce235f54f13428b47717896b17650c78f3cbff4da46ba0ff`
- Contents: scenario snapshots, recipient results, analysis reports, runner/origin event JSONL, provenance manifests, Varnish VSL, ATS metrics, Compose logs and image references.

## Campaign coverage

### Varnish 9.1.0

- 13 pilot analysis reports; 155 recipient rows; all 155 valid.
- T0 mixed-tenant confirmatory: 100 repetitions / 300 recipient rows, all valid: 100 same-tenant follower rows `correct_reuse`, 100 cross-tenant follower rows `unauthorized_reuse` under the declared application-policy isolation rule, and 100 leader rows `inconclusive` by design.
- T0 Vary control: 100 repetitions / 300 valid rows: 100 follower rows `correct_reuse`, 100 cross-Vary rows `correct_partition`, 100 leader rows `inconclusive`.
- T1 homogeneous schedule: 5 repetitions / 15 valid rows; 10 follower rows `correct_reuse`, 5 leaders `inconclusive`.
- T2 large-first-chunk schedule: runner exit code 1; no analysis report was produced. Raw partial event files were retained. **T2 is unvalidated for this Varnish configuration and is not counted as a pass.**

### Apache Traffic Server 10.2.1 — read-while-writer

- 13 pilot analysis reports; 155 recipient rows; all 155 valid.
- T0 mixed-tenant confirmatory: 100 repetitions / 300 valid rows; 100 `correct_reuse`, 100 `unauthorized_reuse`, 100 leader `inconclusive`.
- T0 Vary control: 100 repetitions / 300 valid rows; 100 `correct_reuse`, 100 `correct_partition`, 100 leader `inconclusive`.
- T1 homogeneous schedule: 5 repetitions / 15 valid rows; 10 follower rows `correct_fallback`, 5 leaders `inconclusive`. This does not demonstrate read-while-writer progressive reuse at the tested observation boundary.
- T2 large-first-chunk schedule: 5 repetitions / 15 valid rows; 10 follower rows `correct_fallback`, 5 leaders `inconclusive`. This does not demonstrate T2 progressive reuse in the tested configuration.

### Apache Traffic Server 10.2.1 — isolated open-read-retry

- Four five-repetition pilot cells; 50 recipient rows; all 50 valid.
- Homogeneous eligible control: 10 `correct_reuse`, 5 leader `inconclusive`.
- Mixed-tenant control: 5 `correct_reuse`, 5 `unauthorized_reuse`, 5 leader `inconclusive`.
- Authorization public control: 5 `correct_reuse`, 5 leader `inconclusive`.
- Authorization without shared-cache permission: 5 `correct_fallback`, 5 leader `inconclusive`.
- These are five-repetition pilot observations under the isolated open-read-retry configuration, not a 100-repetition estimate and not direct proof of internal retry/attachment state.

## Interpretation and evidence boundaries

1. Both proxy implementations reproduced the declared T0 mixed-tenant negative-control pattern in the tested configurations. Omitting the application tenant boundary produced recipient-visible unauthorized reuse classifications; the Vary control produced the expected partition classifications.
2. These results apply to the pinned builds, configurations, synthetic scenarios and oracle rules. They are not claims that either product is universally vulnerable or that default configurations share these outcomes.
3. Varnish T1 showed recipient-visible reuse in the homogeneous schedule. ATS T1/T2 followers fell back to independent origin responses in the tested schedules.
4. Varnish T2 did not complete a valid analysis run. Its partial files remain diagnostic evidence only.
5. Standard VSL and ATS metrics/origin correlation do not prove internal follower attachment. Do not upgrade inferred attachment to direct native proof.
6. `inconclusive` leader classifications are intentional and must not be treated as failures or passes.

## Runtime and CI

- Varnish image: `varnish:9.1.0@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff` (linux/amd64).
- ATS image: `trafficserver/trafficserver:10.2.1@sha256:f39a4bce59984fe97a916e99ec15ddfa8c22cdaa7c5843aeff37526ef5d24220` (linux/amd64).
- Adapter smoke captured startup, routing, logs and image provenance for both proxies.
- Phase 6 research, adapter smoke, Rust runner, Python analysis and general pilot workflows all passed on the source commit above.

## Follow-on work

- Investigate Varnish T2 runner exit and obtain a complete, analyzed rerun before making any T2 statement.
- If progressive ATS support is a research objective, vary only the documented cacheability/header timing boundary and repeat the schedule with raw evidence.
- Consider version-matched observational instrumentation if direct attachment evidence is required; instrumentation must not alter cache decisions or delivery.
- Continue Phase 5 E01–E10 follow-on work, especially mixed-eligibility E10 under T1/T2. Phase 6 does not close those earlier gaps.

## Final status

Phase 6 is closed for **advanced adapter integration, pinned runtime reproducibility, T0 pilot/confirmatory validation, and ATS open-read-retry pilot execution**. Varnish T2 remains unvalidated; ATS progressive T1/T2 reuse was not observed in the tested configuration. No pull request merge is performed by this closeout.


## Final ATS native logging closeout addendum — 2026-12-11

The later Phase 6 native logging integration issue is resolved and runtime-validated. Phase 6 Research Campaign [run #127](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48710407020) passed all ten workflow steps on revision `735a1d1f2aa3d32e8d8e3bd86113681878ded626`.

Final evidence artifact:
- Artifact ID: `16486521016`
- Size: 2,201,495 bytes (1,343 files)
- SHA-256: `5d0f6a249220f68beda696bfe8d5e2e1d1e05a98e9ba660c504fb4be644dd41e`

The archive contains nonempty raw ATS native transaction logs and parsed summaries for both treatments. RWW has 777 12-column transaction rows (`HIT_RWW=347`, `HIT_RAM=8`, `MISS=417`, `MISS_HTTP_NON_CACHE=5)); isolated open-read-retry has 51 12-column rows (`HIT_RAM=25`, `MISS=26`). In each case the parser summary count matches the raw data-row count. Runtime effective configuration assertions passed for all four treatment records in both containers.

No `cccs=1` rows were observed, so this run does not establish positive native collapse-success/follower-attachment evidence. The `HIT_RWW` values establish ATS-reported RWW cache classifications only; recipient-level authorization and representation correctness remain determined by the oracle.

**Updated Phase 6 decision:** complete for the planned adapter integration, pinned runtime reproducibility, campaign validation, ATS RWW/open-read-retry execution, and native transaction-log instrumentation/runtime validation. Existing capability limits remain unchanged: Varnish T2 remains unvalidated in the earlier campaign; ATS progressive T1/T2 reuse was not observed in the tested schedules; and this closeout does not close the separate Phase 5/Phase 7 research matrix or assert universal proxy behavior.
