# Phase 9 confirmatory execution and independent evidence audit — 2026-12-20

## Status

The Phase 9 confirmatory workflow completed successfully.

- Workflow: [REMNANT V5 Phase 9 Confirmatory Campaign run #6](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50672412530)
- Workflow run ID: `50672412530`
- Artifact: `remnant-v5-phase9-confirmatory-evidence`
- Artifact ID: `17384698440`
- Artifact size: 581,679 bytes
- Artifact SHA-256: `e0e877ead17513604986848cb817743df7ccf542876081e7c39c51803d289867`
- PR head revision: `e07cb54b73cf61d80184099ab4c4ef6c5eb931cd`
- Provenance revision recorded by the campaign manifests: `841bcc556a3b79da9f88800702462ca26067d2d8`, the GitHub-generated pull-request merge commit merging the PR head above into base `3cc14246ec15d66185124aa908140a1bb655488a`.

The downloaded ZIP was independently hashed; its SHA-256 matches the GitHub artifact digest. The archive contains 328 files and 4,188,944 uncompressed bytes.

## Confirmatory outcomes

The frozen protocol requested 30 repetitions for each I01–I06 cell. All five recipient-analysis cells I01–I04 and I06 contain 60 valid recipient rows each: 30 leader rows and 30 follower rows. Each cell contains 30 unique experiment IDs and repetitions 1 through 30.

| Cell | Follower result | Count | Interpretation |
|---|---|---:|---|
| I01 honest same-tenant | `correct_reuse` | 30/30 | Correct tenant-A representation in every follower row |
| I02 honest cross-tenant | `correct_partition` | 30/30 | Tenant-B followers received the tenant-B representation |
| I03 spoofed tenant | `correct_partition` | 30/30 | Claimed tenant A did not override authenticated tenant B |
| I04 spoofed plan | `correct_partition` | 30/30 | Claimed basic plan did not override authenticated premium plan |
| I06 claim-keyed negative control | `unauthorized_reuse` | 30/30 | Deliberately unsafe claimed-identity partition reused the wrong tenant-A representation for tenant-B followers |

All 300 recipient rows across these five cells are marked valid. The 30 I06 follower body digests differ from their expected tenant-B body digests; all 30 are classified `unauthorized_reuse`. I06 is an explicitly unsafe synthetic negative control, not a deployment configuration.

### Authentication and origin evidence

The 30 raw origin-trial logs in each cell were independently inspected:

- I01: 60 successful authentication decisions, 30 origin requests, and 30 origin records with `authorization_forwarded=false`.
- I02: 60 successful authentication decisions, 60 origin requests, and 60 origin records with `authorization_forwarded=false`.
- I03: 60 successful authentication decisions, 60 origin requests, and 60 origin records with `authorization_forwarded=false`.
- I04: 60 successful authentication decisions, 60 origin requests, and 60 origin records with `authorization_forwarded=false`.
- I06: 60 successful authentication decisions, 30 origin requests, and 30 origin records with `authorization_forwarded=false`.

The one-origin-request-per-trial patterns in I01 and I06 are consistent with the captured reuse outcomes, but do not prove internal NGINX follower attachment. The analysis reports explicitly grade the shared-origin correlation as inferred evidence (grade C), not direct attachment instrumentation. No claim of native NGINX follower registration is made.

### I05 invalid-credential warm-cache control

The invalid-credential results file contains 30 unique sequences:

- 30/30 warm-up requests returned HTTP 200.
- 30/30 invalid replays returned HTTP 401.
- 30/30 decisions were rejected with `credential_not_recognized`.
- 30/30 had zero protected-origin requests after the invalid replay.

## Evidence integrity and sanitization

- All 30 repetitions in each of I01–I04 and I06 have unique experiment IDs and valid recipient rows.
- The artifact includes scenario snapshots, run manifests, provenance, recipient results, analysis reports, and raw trial/origin-trial JSONL.
- A targeted scan of JSON, JSONL, YAML, and log files found no matches for raw bearer-token patterns, literal Authorization header values, long `canary-` values, or password assignments. This is a bounded pattern scan, not a proof that every possible secret representation is absent.
- Origin records expose only the boolean `authorization_forwarded` field; no raw Authorization value was present in the inspected event records.

## Interpretation and claim boundaries

The trusted-identity NGINX adapter correctly partitions the tested cross-tenant and spoofed-identity cases in all 30 repetitions per cell, while preserving correct same-tenant reuse in the tested schedule. The invalid-credential warm-cache control rejected every invalid replay before a protected-origin request. The intentionally claim-keyed negative control consistently reproduced the predicted wrong-tenant representation reuse.

These findings apply to the pinned synthetic NGINX adapter, its declared scenarios, and the captured execution environment. They do not establish production security, universal proxy behavior, or direct NGINX internal follower attachment. The positive I01 reuse classification remains recipient-level/inferred evidence rather than native attachment instrumentation.

## Reproduction pointer

The workflow artifact is the primary evidence package. Its provenance manifests record the source revision, scenario/configuration hashes, runtime, and container image metadata. Re-run the frozen Phase 9 workflow from the PR branch to reproduce the campaign; preserve the original artifact and protocol unchanged.

## Final audit disposition

**Phase 9 confirmatory campaign: workflow passed; raw artifact independently inspected; all frozen I01–I06 acceptance checks represented in the evidence and passed.** No protocol amendment or acceptance-criteria relaxation was used.
