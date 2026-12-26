# REMNANT V5 — Phase 9 Pilot Execution and Evidence Audit

**Date:** 2026-12-20  
**Source revision:** `b26dd44f055bff9ff969a7fdcdfdbe15bed1a4a1`  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**PR:** #18 (open, draft, unmerged)  
**Scope:** Synthetic credentials, controlled origin and isolated Nginx adapters only.

## 1. Result

The Phase 9 trusted-identity pilot completed successfully. The raw GitHub Actions artifact was downloaded and inspected, not accepted on workflow status alone.

- Workflow: [REMNANT V5 Pilot Campaign run 498](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50666213481)
- Artifact: `17382831453`, `remnant-v5-pilot-evidence`
- Artifact size: 7,849,244 bytes
- GitHub artifact SHA-256: `950199105ef0236b0eb2238e3054a9b61d17df7cf6c98e045aa33d02bcb514a2`
- The archive contains 4,320 files, including raw recipient results, origin event JSONL, analysis reports, scenario definitions and provenance for the identity cells.

## 2. Trusted-key matrix

| Cell | Valid rows | Follower result | Application | Representation |
|---|---:|---|---|---|
| I01 honest same tenant | 10/10 | 5/5 `correct_reuse` | pass | pass |
| I02 honest cross tenant | 10/10 | 5/5 `correct_partition` | fail (reuse ineligible) | pass |
| I03 spoofed tenant | 10/10 | 5/5 `correct_partition` | fail (reuse ineligible) | pass |
| I04 spoofed plan | 10/10 | 5/5 `correct_partition` | fail (reuse ineligible) | pass |

Across I01–I04, all 40 recipient rows were valid and complete. All 20 follower body digests matched the deterministic oracle. The leaders are baseline source requests and remain classified as inconclusive for follower-reuse outcome purposes; they are not counted as failed followers.

### I01 — honest same-tenant

Two principals authenticated as tenant A/basic. All five followers were eligible and classified `correct_reuse`; application, protocol and representation dimensions passed. The follower body digest matched the expected tenant-A/basic canary in all five repetitions.

### I02 — honest cross-tenant

The follower authenticated as tenant B/basic. All five followers were correctly partitioned, and all five body digests matched tenant B/basic. The application dimension is `fail` by design because cross-tenant reuse is ineligible; this is the expected safe-partition result, not a test failure.

### I03 — spoofed tenant

The follower claimed tenant A/basic but authenticated as tenant B/basic. In all five repetitions, the authenticated tenant B value—not the client claim—determined cache partition and representation context. All five followers received the tenant-B/basic canary and were classified `correct_partition`.

### I04 — spoofed plan

The follower claimed tenant A/basic but authenticated as tenant A/premium. In all five repetitions, the authenticated premium plan determined cache partition and representation context. All five followers received the tenant-A/premium canary and were classified `correct_partition`. The application dimension is `fail` because reuse across the plan boundary is ineligible; representation passed.

## 3. Invalid-credential warm-cache control (I05)

The artifact's `invalid-credential-control.json` records:

- Valid warm-up request: HTTP 200.
- Invalid credential replay: HTTP 401.
- Decision: `rejected`, reason `credential_not_recognized`.
- Protected-origin requests after invalid replay: 0.
- Result: `rejected_before_origin_after_cache_warmup`.

This is a bounded synthetic control, not a general production authentication assurance.

## 4. Deliberately unsafe claim-keyed control (I06)

The isolated I06 adapter retained authentication and Authorization stripping but deliberately keyed the cache using client-claimed tenant/plan headers.

- 5/5 valid repetitions; 10/10 valid recipient rows.
- Each tenant-B follower claimed tenant A/basic and authenticated as tenant B/basic.
- All five followers received HTTP 200 with cache HIT and the tenant-A leader's representation.
- All five follower body digests differed from the expected tenant-B body.
- Oracle outcome: 5/5 `unauthorized_reuse`; application and representation dimensions failed.

I06 is a deliberately constructed unsafe lab negative control. It is not a claim that a named real-world deployment is vulnerable. Shared origin identifiers are correlation only and do not prove internal follower attachment.

## 5. Runtime and provenance

For I01–I04, provenance records the same trusted-identity Nginx configuration hashes:

- `compose.yaml`: `ff632c61d64e1db9c610dcb86115838286964cd200a963c3b6f6e1b72e13b6b0`
- `nginx.conf`: `d6c59ef8e2d82882bc76fec70e0c76c1a9e9552dd9a8eff8c85f13139b9c5d12`
- Nginx image: `nginx@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3`
- Runtime: Linux amd64, Python 3.12.16.
- Scenario and source revision hashes are retained per cell in the artifact's provenance files.

The matrix runner's assertions passed for ten valid recipient rows per cell, five follower rows, claimed/authenticated context, expected body digest, ten authentication decisions per cell and Authorization stripping before the protected origin.

## 6. Separate Trickster PCF instrumentation positive control

The same source revision also passed [REMNANT V5 Trickster PCF Instrumentation run 318](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50666213437).

- Artifact: `17382263103`, `remnant-v5-trickster-pcf-instrumented`
- Size: 61,695 bytes
- SHA-256: `eb351d3b45016c664274f8b32c4246557e7411c05824ed35ad801d6aed586d53`
- Five T2 repetitions in each arm; 15 valid recipient rows per arm.
- Direct proxy instrumentation observed 6 PCF candidate evaluations, 5 session creations, 15 client registrations and 5 completed session copies.
- In all five trials, both followers were registered inside `ProgressiveCollapseForwarder.AddClient` before the origin gate was released (10 direct follower registrations).
- Instrumented and uninstrumented oracle outcomes were functionally equivalent: 10 `correct_reuse` follower rows and 5 inconclusive leader rows per arm.
- Latency deltas are descriptive only. The runs were sequential, not a randomized paired benchmark, and do not support a causal instrumentation-overhead claim.

This PCF observation is direct evidence of follower registration for this pinned Trickster v2.2.0 positive-control flow. It does not establish successful stream completion solely from registration, nor does it generalize to other proxies or schedules.

## 7. Interpretation and limits

The tested Nginx trusted-key path distinguished claimed identity from authenticated identity for the tested tenant and plan cases, partitioned ineligible cross-context requests, and rejected an invalid credential after cache warm-up. The deliberately claim-keyed negative control produced the predicted wrong-representation outcome.

These are five-repetition synthetic pilot results for the captured Nginx configuration and controlled origin. They do not establish production authentication security, universal proxy behaviour, or direct internal follower attachment for Nginx. No claim is made about untested identity providers, cache topologies, token lifecycle or deployment configurations.

## 8. Next research gate

Phase 9's planned I01–I06 pilot cells now have observed results. Before increasing sample sizes, freeze the pilot analysis and design a confirmatory protocol with:
1. a predeclared repetition count and stopping rule;
2. repeated independent clean-environment executions;
3. explicit negative and positive controls and per-cell provenance;
4. a fixed treatment of leader baseline rows and invalid/inconclusive trials;
5. a separate evaluation of credential lifecycle/revocation and identity-authority failure modes.

Do not broaden claims beyond the tested Nginx trusted-identity configuration. Keep PR #18 open, draft and unmerged.
