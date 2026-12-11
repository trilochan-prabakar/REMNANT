# Phase 7.3 — Varnish T2 Failure Diagnosis

**Audit date:** 2026-12-10  
**Evidence source:** GitHub Actions run [#48586439097](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48586439097), artifact `remnant-v5-phase-6-research-evidence` (artifact ID `16425226394`, SHA-256 `8ee1c92913944675a085e2f6aaf75319541f8a14f3524aff937b89a13a4b7718`).  
**Pinned proxy:** Varnish 9.1.0, linux/amd64, `varnish@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff`.

## Reproduction result

The previously recorded Varnish T2 unsuccessful exit was **not reproduced** by the retained Phase 6 schedule artifact. The same pinned Varnish image completed the five-repetition T2 client-visible first-chunk schedule:

- `schedule-execution.json`: `runner_exit_code: 0`, `analysis_present: true`.
- Recipient analysis: 15/15 valid rows across five trials.
- Outcomes: 10 `correct_reuse` follower rows; five leader rows `inconclusive` by design; zero timeout, incomplete response, unauthorized reuse or representation mismatch rows.
- The runner observed an 8,257-byte first chunk at the leader before dispatching the two followers; both followers observed headers and that first chunk before the later-chunk gate release in the inspected trial trace.
- Varnish T1 homogeneous schedule also completed: 15/15 valid rows, 10 `correct_reuse`, five leader `inconclusive`.

This is a successful client-observable schedule and recipient-outcome result for the tested homogeneous diagnostic. It is **not** direct evidence that Varnish has an internal follower-attachment event, and it is not a mixed-eligibility E10 result.

## Diagnosis and caveats

1. The prior failure is not reproduced in this retained run. The available artifact does not contain enough information to attribute the earlier failure to a specific root cause; it would be inaccurate to claim a proven root cause.
2. The T2 fixture uses an 8 KiB first chunk to make the leader's first chunk visible to the client before later chunks are released. This is a fixture/schedule control, not evidence of Varnish-specific progressive follower streaming.
3. The shared T2 fixture's `proxy_profile` field says `trickster-progressive` even when the actual Varnish or ATS adapter is selected. The provenance manifest correctly records the actual image digest and adapter configuration hashes, but the scenario label is misleading. Treat image/config provenance as authoritative for the tested proxy and correct this fixture metadata before the next campaign.
4. No timeout was reclassified as a correctness failure; the report retains its declared outcome taxonomy.

## P7.3 disposition

**Reproduction status:** historical failure not reproduced in the retained five-trial T2 run.  
**Cell status:** schedule executable and analysis-valid for the homogeneous T2 diagnostic; mixed E10 T2 remains a separate experiment.  
**Root cause of original failure:** unresolved from available evidence.  
**Required follow-up:** correct the generic proxy-profile label, rerun the schedule on the final Phase 7 commit, and retain both old and new artifacts. Do not erase the historical unsuccessful result.


## Phase 7 E10 T2 reproduction update — 2026-12-10

**Source revision:** `02cb6928966fa4f2e17ae3926e1f51cd3eabd5a8`  
**Campaign:** [Phase 7 Cross-Proxy E10 #59](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48591406469), artifact `16426503998`.

The bounded Phase 7 campaign did not produce a valid Varnish E10 T2 report for either mixed-eligibility or all-ineligible controls:

- Mixed E10 T2 completed two trials, then trial 3 aborted while waiting for the leader's client-visible first body chunk; no analysis report was emitted.
- All-ineligible E10 T2 completed three trials, then trial 4 aborted at the same observation barrier; no analysis report was emitted.
- The explicit runner reason was `timed out waiting for leader client first body chunk before T2 followers`; partial runner/origin evidence and Compose logs were retained.

This does not contradict the earlier homogeneous T2 diagnostic: that separate schedule completed five trials. The combined evidence says the tested Varnish E10 T2 schedules are not yet analysis-valid, while a homogeneous T2 diagnostic can complete. The reason for the E10 barrier failures remains unresolved. Do not infer a Varnish product-wide inability or count partial trials as valid. See the [Phase 7 closeout](phase-7-closeout-2026-12-10.md) for the complete cell accounting.
