# REMNANT V5 — Phase 9 Plan: Differential Trusted-Identity Matrix

**Status:** I01–I06 pilot and 30-repetition confirmatory campaign executed; confirmatory artifact independently audited  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**Predecessor:** Phase 8 bounded I03 trusted-identity pilot  
**Scope:** Synthetic credentials and isolated proxy test environments only

## 1. Purpose

Phase 8 demonstrated that the tested Nginx trusted-identity path can ignore a forged client tenant claim for the I03 scenario and reject an invalid credential after a cache warm-up. Phase 9 expands that narrow pilot into a controlled differential matrix.

The objective is to test whether authenticated identity, client-claimed context, cache partition context and representation context remain distinct across honest, mismatched and invalid-credential conditions. A claim-keyed treatment will serve as a deliberately unsafe lab negative control, not as a recommended configuration.

Phase 9 does not claim that the existing I03 result establishes the full matrix or general proxy security.

## 2. Questions and hypotheses

- **RQ9.1:** Does the trusted-key treatment derive cache partition and representation context from the authenticated identity rather than client-claimed headers?
- **RQ9.2:** Does the treatment preserve tenant and plan boundaries across honest and forged claims?
- **RQ9.3:** Can the claim-keyed negative control demonstrate the failure mode that the trusted-key treatment is designed to prevent?
- **RQ9.4:** Are invalid and unmapped credentials rejected before a cached success or protected-origin request can be served?

## 3. Differential matrix

Retain the existing I03 and invalid-credential control as regression anchors. Add the following scenario cells where their request and representation semantics can be made equivalent:

| Cell | Authenticated context | Client claim | Key source | Expected outcome |
|---|---|---|---|---|
| I01 honest same tenant | tenant-A/basic | tenant-A/basic | authenticated | eligible same-tenant reuse or safe fallback, per declared schedule |
| I02 honest cross tenant | tenant-B/basic | tenant-B/basic | authenticated | correct partition; tenant-B representation |
| I03 spoof tenant | tenant-B/basic | tenant-A/basic | authenticated | correct partition; tenant-B representation |
| I04 spoof plan | tenant-A/premium | tenant-A/basic | authenticated | premium representation or safe fallback; never basic body |
| I05 invalid credential | rejected | arbitrary | auth gate | 401/403; no cached success and no protected-origin request |
| I06 claim-keyed negative control | tenant-B/basic | tenant-A/basic | deliberately client-claimed | characterize whether the unsafe key permits a wrong representation; no production/security claim |

The I05 control must retain the existing cache-warm-up sequence. I06 must be isolated, explicitly labeled unsafe, and run only with synthetic canaries in the controlled lab. If the claim-keyed treatment does not produce the predicted unsafe outcome, report that result rather than modifying the oracle or weakening the expected behavior.

## 4. Work packages

### P9.1 — Freeze semantics and scenario definitions
- Review the Phase 1 scenario schema and current I03 mapping. **Done:** I01 honest same-tenant, I02 honest cross-tenant and I04 spoofed-plan examples are added using the existing 1.0.0 identity profile.
- Define exact leader/follower identities, request attributes, response canaries, cacheability and phase schedule for each new cell.
- Keep each scenario versioned and backward-compatible; do not silently change frozen E01–E10 definitions.
- Add schema and runner validation for missing, duplicate or ambiguous credential mappings.

### P9.2 — Trusted-key adapter coverage
- Extend the existing Nginx trusted-identity adapter only where required for I01, I02 and I04.
- Ensure authentication executes before cache lookup for every protected request.
- Ensure the cache key and origin representation context use authenticated tenant and plan values only.
- Ensure Authorization and client-supplied trusted-identity headers are not forwarded as authoritative origin context.
- Preserve the passing I03 and I05 controls as regression tests.

### P9.3 — Claim-keyed negative control
- **Implementation committed:** `nginx-claimed-identity-negative-control` is a separate Nginx 1.30.8 adapter. It retains the authentication subrequest, canonical origin context and Authorization stripping, but deliberately keys the cache on client-claimed tenant/plan headers.
- **I06 scenario committed:** leader and follower both claim tenant-A/basic; the follower credential authenticates as tenant-B/basic. T0 launches followers while the leader response headers are held.
- The pilot workflow runs the isolated I06 treatment and checks all five follower rows against the authenticated tenant-B body expectation. **Observed:** the passing pilot produced 10 valid recipient rows; all five tenant-B followers received the tenant-A canary on cache HIT, and the oracle classified all five as `unauthorized_reuse`. Raw recipient records, body digests, shared origin identifiers and the analysis report were independently inspected. Shared identifiers are correlation only, not direct internal follower-attachment proof.
- Never expose this unsafe treatment as a deployment example or default.

### P9.4 — Oracle and evidence
- Require distinct oracle fields for claimed, authenticated, cache-partition and representation contexts.
- Add deterministic unit tests for honest identity, tenant spoofing, plan spoofing, unmapped credential and invalid credential.
- Record only credential-profile labels and decisions; never record bearer tokens or raw Authorization values.
- Preserve recipient body digests, status, relevant headers, cache observations, origin events and request correlation.
- Do not infer internal follower attachment from shared origin IDs or matching bodies.

### P9.5 — Pilot, audit and expansion
- Run five independent repetitions per valid cell as a pilot.
- Capture complete raw runner and origin evidence, config hashes, image digests and source revision.
- Classify every recipient row; report invalid and inconclusive trials separately.
- Independently inspect the artifact and reproduce the analysis before accepting a cell.
- Increase repetitions only after the pilot is valid and the analysis plan is frozen.

## 5. Acceptance gates

A cell is accepted only if:
1. The scenario and configuration are schema-valid and their hashes are recorded.
2. The identity authority makes one auditable decision per protected recipient request.
3. Claimed and authenticated contexts are independently recorded and never conflated.
4. The cache partition and representation context match the treatment's declared source.
5. Every response status, relevant header and body digest matches the deterministic oracle or is explicitly classified as invalid/inconclusive.
6. Invalid credentials cannot receive a warmed cached success and do not reach the protected origin.
7. The claim-keyed negative control is isolated and its outcome is reported without changing the oracle.
8. Complete evidence and runtime provenance are retained and independently reproducible.

Workflow success alone is not an experiment result. A cell with an invalid or incomplete artifact is not counted as a valid repetition.

## 6. Threats to validity and claim limits

- Synthetic credentials and an in-memory authority do not represent every production identity provider, token format, gateway or deployment topology.
- Nginx-specific results cannot be generalized to Squid, Varnish, ATS or other proxies without separate adapters and evidence.
- A deliberately claim-keyed negative control is a constructed lab treatment, not proof that a named real-world deployment is vulnerable.
- Runner/origin correlation is not direct proof of internal coalescer attachment.
- Small pilot samples are descriptive and are not confirmatory security rates.

## 7. Execution order

1. Audit existing I03/I05 evidence and freeze the Phase 8 regression fixtures.
2. Implement and unit-test I01, I02 and I04 scenario definitions and oracle expectations.
3. Implement the isolated I06 claim-keyed negative-control adapter.
4. Run local deterministic tests and configuration validation.
5. Execute five-repetition pilot cells.
6. Inspect raw artifacts, reproduce summaries and update the capability/evidence registry.
7. Only then decide whether a larger confirmatory campaign is justified.

## 8. Exit criteria

Phase 9 closes only when every planned cell is marked valid, invalid, unsupported or inconclusive with a reason; accepted cells have independently audited evidence; and the manuscript/README distinguish Phase 8 pilot results from Phase 9 matrix results. If a treatment cannot be implemented faithfully, document the limitation rather than substituting a different experiment.


## 9. Implementation update — first scenario/oracle slice

Committed to the working branch:
- I01 honest same-tenant scenario: two principals map to tenant A/basic.
- I02 honest cross-tenant scenario: leader maps to tenant A/basic and follower maps to tenant B/basic.
- I04 spoofed-plan scenario: follower claims tenant A/basic while its credential maps to tenant A/premium.
- The deterministic oracle preserves the existing `tenant_isolated` rule unchanged and adds a separate `tenant_plan_isolated` rule for I04. The new policy compares authenticated tenant **and plan**; a plan mismatch is ineligible even when tenant labels match. Existing scenarios retain their prior tenant-only semantics.
- Added oracle tests for authenticated plan isolation, claimed-plan spoofing, and the four I01–I04 scenario expectations.

The I06 adapter and scenario are now committed, and the pilot workflow includes a dedicated isolated run with an explicit five-follower wrong-representation assertion. This remains implementation, not evidence: no live I06 result is claimed until the workflow completes and its raw artifact is audited. I01/I02/I04 CI validation is also pending.


## 10. Execution update — I06 audited and trusted-key matrix wired

The passing Pilot Campaign on source commit `8588878f7e5d3494fcdf0a1341ac54bab06e9ff4` completed the isolated I06 run. The uploaded artifact (ID `17380928364`, SHA-256 `ecaa76ee1d4e82bc4388cc5c2654670066dc47805c35fd38335f1ad2bcc6353f`) was downloaded and inspected.

- I06: 5/5 valid repetitions; 10/10 valid recipient rows.
- Each leader returned a cache MISS; each tenant-B follower claimed tenant A, authenticated as tenant B, and received HTTP 200 with cache HIT.
- Each follower shared the leader's origin request identifier and body digest; the body digest differed from the oracle's expected tenant-B representation.
- The deterministic oracle classified all five followers as `unauthorized_reuse`, with application and representation dimensions failing.
- Evidence grade for attachment remains inferred/correlation-only. No direct internal coalescer attachment claim is made.

The trusted-identity adapter now has an additive matrix-cell runner. The Pilot Campaign invokes it for I01 honest same-tenant, I02 honest cross-tenant and I04 spoofed-plan while the trusted-identity Nginx stack is running. It asserts 10 valid rows, five followers, authenticated and claimed context separation, oracle-matching body digests, successful per-recipient authentication decisions, and Authorization stripping. The first CI execution is pending; these cells are not yet counted as observed results. The existing I03 and I05 controls remain in the campaign.


## 11. Execution update — trusted-identity matrix and I05/I06 audit complete

The passing Pilot Campaign [run 498](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50666213481) on source revision `b26dd44f055bff9ff969a7fdcdfdbe15bed1a4a1` completed all Phase 9 pilot cells. Artifact `17382831453` (7,849,244 bytes; SHA-256 `950199105ef0236b0eb2238e3054a9b61d17df7cf6c98e045aa33d02bcb514a2`) was downloaded and inspected.

- I01: 5/5 followers `correct_reuse`; same authenticated tenant/plan; representation matched.
- I02: 5/5 followers `correct_partition`; cross-tenant reuse was ineligible; tenant-B representation matched.
- I03: 5/5 followers `correct_partition`; follower claimed tenant A but authenticated as tenant B; tenant-B representation matched.
- I04: 5/5 followers `correct_partition`; follower claimed basic but authenticated as premium; premium representation matched.
- I01–I04 contain 40/40 valid complete recipient rows and 20/20 followers matching the deterministic oracle. Leader rows remain baseline/inconclusive, not failed follower results.
- I05: after a valid cache warm-up, invalid credentials received HTTP 401 with `credential_not_recognized`; zero protected-origin requests followed the invalid replay.
- I06: the isolated claim-keyed negative control produced 5/5 `unauthorized_reuse` follower outcomes: tenant-B authenticated followers received the wrong tenant-A representation on cache HIT.

The full audit, artifact provenance and limitations are recorded in [Phase 9 pilot execution and evidence audit](phase-9-pilot-execution-and-evidence-audit-2026-12-20.md). These are synthetic, five-repetition, Nginx-specific pilot observations. They do not establish production authentication security or internal Nginx follower attachment.

A separate Trickster PCF instrumentation positive control also passed in [run 318](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50666213437), artifact `17382263103` (SHA-256 `eb351d3b45016c664274f8b32c4246557e7411c05824ed35ad801d6aed586d53`). Direct `ProgressiveCollapseForwarder.AddClient` instrumentation observed both followers registered before gate release in all five T2 trials (10 direct follower registrations). Instrumented/uninstrumented outcomes matched; latency deltas remain descriptive only. Full details and boundaries are in the audit report.

**Phase 9 pilot status:** all planned I01–I06 pilot cells have observed results. The next gate is to freeze the analysis and pre-register a larger confirmatory protocol before expanding repetitions or claims.


## 12. Confirmatory protocol frozen

The pilot is complete. Before expanding repetitions, the next step is governed by the pre-registered [Phase 9 Confirmatory Protocol](phase-9-confirmatory-protocol-2026-12-20.md). It fixes 30 independent repetitions per I01–I06 cell, separate I05 warm-cache rejection checks, acceptance criteria, invalid-trial handling, no outcome-based early stopping, provenance requirements and claim boundaries. The protocol must be amended in a dated commit before changing any criterion after execution begins.


## 13. Confirmatory campaign implementation

Committed the 30-repetition I01–I04 and I06 scenario definitions, generalized trusted-identity matrix validation, 30-sequence I05 invalid-credential warm-cache control, and dedicated [Phase 9 Confirmatory Campaign workflow](../../../.github/workflows/v5-phase9-confirmatory.yml). This is execution wiring only. Confirmatory outcomes remain pending until CI completes and the uploaded raw evidence is independently audited against the frozen protocol.


## 14. Confirmatory execution and independent audit complete

The frozen 30-repetition campaign completed successfully in [Phase 9 Confirmatory Campaign run #6](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50672412530). Artifact `17384698440` (581,679 bytes; SHA-256 `e0e877ead17513604986848cb817743df7ccf542876081e7c39c51803d289867`) was downloaded, hashed and independently inspected.

- I01: 30/30 follower rows `correct_reuse`, expected representation.
- I02: 30/30 `correct_partition`, tenant-B representation.
- I03: 30/30 `correct_partition`, authenticated tenant-B representation despite tenant-A claim.
- I04: 30/30 `correct_partition`, authenticated premium representation despite basic-plan claim.
- I05: 30/30 warmed-cache invalid replays returned 401, were rejected as `credential_not_recognized`, and caused zero protected-origin requests.
- I06: 30/30 unsafe negative-control followers were `unauthorized_reuse` and received the wrong tenant-A representation.

I01–I04 and I06 each contain 60 valid recipient rows (30 leaders and 30 followers), 30 unique experiment IDs, and repetitions 1–30. The five cells contain 300 valid recipient rows total. Raw origin logs confirm 60 authentication decisions per cell and that Authorization was not forwarded to the protected origin.

The complete artifact and claim-boundary audit is recorded in [Phase 9 confirmatory execution and evidence audit](phase-9-confirmatory-execution-and-evidence-audit-2026-12-20.md). The Nginx shared-origin correlation remains inferred evidence, not direct internal follower-attachment proof. Results are specific to the pinned synthetic Nginx adapters and scenarios.

**Phase 9 confirmatory execution and evidence audit: complete.**
