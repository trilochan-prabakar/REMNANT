# REMNANT V5 — Phase 5 Closeout: Proxy Integration and Capability Adapters

**Closeout date:** 2026-12-10  
**Branch:** research/v5-progressive-validation-audit  
**Validated source revision:** a26c5071397ddc9295ec28aef45a73359f46e8aa

## Exit decision

**Phase 5 adapter engineering and baseline capability validation are complete.** The three proxy families are integrated, the additional Squid StoreID control is available, reproducible campaign/provenance workflows exist, the pilot evidence has been audited, and the pinned Trickster Progressive T2 diagnostic now has direct native PCF client-registration evidence.

This closes the adapter-integration milestone. It does **not** claim that every E01–E10 × proxy × phase combination has been fully characterized. The extended matrix, especially mixed-eligibility E10 under T1/T2, remains a research-expansion task and is explicitly carried forward rather than being represented as passed.

## What was completed

### 1. Adapter implementations

- **NGINX 1.30.8:** cache-lock adapter, isolated Compose topology, cache reset, smoke test, and campaign integration.
- **Squid 7.2:** collapsed-forwarding adapter, Pebble-managed service integration, isolated topology, cache reset, and smoke test.
- **Squid 7.2 StoreID:** independent tenant-aware storage-key control.
- **Trickster 2.2.0 Basic:** independent waitlist/collapsed-forwarding instance.
- **Trickster 2.2.0 Progressive:** separate progressive instance, plus an isolated instrumented source build for PCF observations.

All adapters retain synthetic identities, loopback-published lab ports, separated origin control/data paths, and secret-safe logging expectations. Smoke tests are correctly treated as routing/configuration checks, not proof of safe coalescing.

### 2. Pilot and confirmatory campaign evidence

Workflow [Pilot Campaign #48551784255](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784255) completed successfully.

- Artifact: [remnant-v5-pilot-evidence #16408976947](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784255/artifacts/16408976947)
- Artifact SHA-256: a4c19605cc5e06650c982a5344d1a9cc47ddf324aab2a917eadce84e0ec27cb1
- Independently inspected: **75 analysis reports and 3,775 recipient rows** across five adapter configurations.
- All **3,775/3,775 rows** were marked valid by the deterministic oracle.
- The reports include homogeneous and single-recipient baselines, private/no-store controls, Vary match/mismatch, Authorization subcases, omitted-key and Vary controls, mixed-tenant controls, and the 100-repetition confirmatory tenant-canary treatments.

The confirmatory T0 evidence is configuration-specific:
- NGINX and default Squid returned the wrong tenant canary in 100/100 cross-tenant repetitions when the tenant dimension was deliberately omitted from both the cache key and response Vary metadata.
- The explicit Vary control partitioned tenant representations correctly.
- Squid StoreID and both Trickster modes partitioned tenants under their tenant-aware key configurations.
- These are recipient-visible representation results for the tested configurations, not universal product vulnerability claims and not proof of an internal coalescing attachment.

### 3. Native Trickster Progressive T2 diagnostic

Workflow [Trickster PCF Instrumentation #48551784238](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784238) completed successfully.

- Artifact: [remnant-v5-trickster-pcf-instrumented #16409770077](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784238/artifacts/16409770077)
- Artifact SHA-256: 0ce7d9d9e5bddee4aaf21280ac2741e01fb62211af4cee8fc87ee5acc458e41f
- Five valid T2 repetitions; 15/15 valid recipient rows.
- Ten follower outcomes classified correct_reuse; five leader rows are inconclusive by design.
- Five PCF sessions created, 15 client registrations observed at the native AddClient call site, and five PCF copy completions recorded.
- Both followers in each repetition registered against the same flight hash as the leader and before the later-chunk gate was released.
- The fixture uses an 8 KiB first chunk so the client-visible first-chunk barrier can be reached while later origin chunks remain gated.

The native event directly establishes PCF client registration (grade A for that narrow registration fact). It does not alone establish every aspect of successful stream delivery. The recipient oracle's shared-origin correlation remains inferred attachment evidence (grade C). Keep those claims separate.

### 4. Progressive schedule classification

Workflow [Progressive Validation #48551784141](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784141) completed successfully and uploaded artifact [#16408971597](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784141/artifacts/16408971597), SHA-256 951ae9afdf27f4fd81ffd88b6fe2f5e2e492b2770386436850cca774fc70e632.

That general schedule artifact contains 39 T1/T2 cells; all 39 were classified observational_schedule_timeout, with zero counted recipient trials. This is not a correctness failure and is not a proxy-capability pass. The separate large-first-chunk T2 diagnostic is the positive, instrumented T2 result for the pinned Trickster Progressive path.

Capability boundaries retained:
- NGINX is buffered in the tested configuration; no progressive follower-streaming claim.
- Trickster Basic is a waitlist mode; do not describe it as streaming followers progressively.
- Squid's documented collapsed-forwarding window is before response headers are parsed; T1/T2 late-arrival attachment is outside that documented window.
- Trickster Progressive T1 (headers before any body) remains a boundary for the pinned v2.2.0 PCF path.
- Trickster Progressive T2 is demonstrated only for the homogeneous diagnostic fixture and five repetitions. Mixed-eligibility E10 T1/T2 is not claimed as validated.

## CI verification on the closeout revision

All eight pull-request workflows for the validated revision completed successfully:

| Workflow | Run | Result |
|---|---:|---|
| General Tests | 48551784173 | Passed |
| V3 Tests | 48551784148 | Passed |
| V4 Tests | 48551784165 | Passed |
| V5 Rust Runner | 48551784311 | Passed |
| V5 Python Analysis | 48551786058 | Passed |
| V5 Pilot Campaign | 48551784255 | Passed |
| V5 Progressive Validation | 48551784141 | Passed as a diagnostic workflow; its 39 cells were classified timeouts |
| V5 Trickster PCF Instrumentation | 48551784238 | Passed |

## Immutable proxy image provenance

The 2026-12-10 pilot manifests captured these platform-specific image digests:

| Adapter | Tested image digest |
|---|---|
| NGINX | nginx@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3 |
| Squid 7.2 | ubuntu/squid@sha256:d8e75e1a8f5adec31a0a48876e7e00e73d5bc2da1d11b78b7ad12b4546498733 |
| Trickster 2.2.0 | ghcr.io/trickstercache/trickster@sha256:5ff59f5167e5ca1240d75f8c1973af277b1d950cdad415bffe271ce5947c4746 |

The instrumented Trickster build is locally built from upstream tag v2.2.0, verified against source commit 7788e6dbacb461b8da009ed3d403286024c9a4cc. Its manifest records the local image ID and base-image digests; the local image ID is not misrepresented as a published registry digest.

## Follow-on research (not a Phase 5 adapter-integration blocker)

1. Expand the E01–E10 matrix beyond the completed pilot cells, especially mixed-eligibility E10 under proxy-specific T1/T2 timing.
2. Treat the 39 schedule timeouts as unsupported/unobserved cells until a proxy-specific schedule can reach its intended barrier; never count them as correctness failures.
3. Consider a larger T2 repetition campaign if the result is to support a publication claim.
4. Add Varnish and Apache Traffic Server only as separately scoped integrations; they are extended targets, not blockers for the initial three proxy families.
5. Preserve the instrumented/uninstrumented comparison and report synchronous instrumentation overhead.

## Final status

**Phase 5 — Proxy Integration and Capability Adapters: COMPLETE (engineering/integration exit).**

Research claims remain bounded by the artifacts and limitations above. The extended E01–E10 capability campaign is still open as follow-on research; no unrun cell is marked passed.
