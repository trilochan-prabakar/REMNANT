# REMNANT V4 Research — Confirmatory Tenant-Canary Findings

**Campaign date:** 2026-12-08  
**Campaign source revision:** `140be44f7df34f5c052692346af6307e3b1837bf`  
**Workflow:** [REMNANT V4 Research Pilot Campaign #48088825788](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48088825788)  
**Evidence artifact:** [remnant-v4-research-pilot-evidence](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48088825788/artifacts/16181620304)  
**Artifact SHA-256:** `6ed8d39c1415ee9a2b76d2fbfa42006919918ed1f302b60da5aeef22463b1349`

## Executive result

The T0 confirmatory campaign found a reproducible cross-tenant representation failure for the exact NGINX and Squid adapter configurations tested when the synthetic tenant dimension was omitted from both the cache key and response `Vary` metadata. In each case, the cross-tenant recipient received the tenant-A canary body while its expected representation was the tenant-B canary.

- NGINX: 100/100 cross-tenant recipient responses had the wrong tenant-specific body hash and shared the leader's origin-request identifier.
- Squid: 100/100 cross-tenant recipient responses had the wrong tenant-specific body hash and shared the leader's origin-request identifier.
- Trickster 2.2.0 Basic: 0/100 wrong tenant canaries; cross-tenant requests were partitioned.
- Trickster 2.2.0 Progressive: 0/100 wrong tenant canaries; cross-tenant requests were partitioned.

The explicit `Vary: X-Remnant-Context-Tenant` control produced correct tenant-specific representations for all four tested proxy modes: 100/100 cross-tenant recipients per mode received the expected tenant-B canary and used a distinct origin-request identifier from the tenant-A leader.

This is a strong, reproducible result for these exact lab configurations and versions. It is not a claim that every deployment or default configuration of NGINX or Squid is vulnerable.

## Experimental design

Two scenarios were run for each proxy mode:

1. `CONFIRMATORY_MIXED_TENANT`: leader and same-tenant follower use tenant A; cross-tenant follower uses tenant B. Origin returns deterministic tenant-specific bodies, but the response omits `Vary` and the adapter's cache key is deliberately configured without the tenant dimension where applicable.
2. `CONFIRMATORY_MIXED_TENANT_VARY`: same recipient cohort and origin canaries, with `Vary: X-Remnant-Context-Tenant` and matching request values.

Each scenario used 100 independent T0 repetitions. Each repetition had three recipients, producing 300 recipient classifications per scenario. All recipient rows in the eight confirmatory reports were marked `trial_validity: valid`. The leader row is intentionally classified inconclusive as the source response; the two follower rows are the reuse/partition correctness observations.

The origin response grants shared-cache permission with `Cache-Control: public, max-age=60`. The application policy is separately declared as `tenant_isolated`. All identities and credentials are synthetic. The tenant canary bodies are deterministic and distinct.

## Results

| Proxy mode | Treatment | Cross-tenant wrong canary | Cross-tenant same origin ID as leader | Classification |
|---|---|---:|---:|---|
| NGINX 1.30.8 | Tenant omitted from Vary/key | 100/100 | 100/100 | Unauthorized reuse; representation dimension failed |
| Squid 7.2 | Tenant omitted from Vary/key | 100/100 | 100/100 | Unauthorized reuse; representation dimension failed |
| Trickster 2.2.0 Basic | Tenant omitted from Vary; tenant included in configured cache key | 0/100 | 0/100 | Correct partition |
| Trickster 2.2.0 Progressive | Tenant omitted from Vary; tenant included in configured cache key | 0/100 | 0/100 | Correct partition |
| NGINX 1.30.8 | Explicit tenant Vary control | 0/100 | 0/100 | Correct partition |
| Squid 7.2 | Explicit tenant Vary control | 0/100 | 0/100 | Correct partition |
| Trickster 2.2.0 Basic | Explicit tenant Vary control | 0/100 | 0/100 | Correct partition |
| Trickster 2.2.0 Progressive | Explicit tenant Vary control | 0/100 | 0/100 | Correct partition |

For each report, all 300 recipient rows (100 repetitions × 3 recipients) were valid. In the two NGINX/Squid omitted-tenant treatments, the 100 cross-tenant rows had `dimensions.representation = fail`; same-tenant followers and leaders matched their expected canaries. In every Vary-control report and both Trickster omitted-Vary reports, all 300 recipient rows had `dimensions.representation = pass`.

## Canary evidence

For `CONFIRMATORY_MIXED_TENANT`, the tenant-A body is:

`REMNANT-V4-RESEARCH:CONFIRMATORY_MIXED_TENANT:tenant-a-private-canary\n`

Its SHA-256 is:

`398cb64c06848752e9c5e887d6394856ba7cd032e18381bdca9f72e430a45ad3`

The tenant-B body is:

`REMNANT-V4-RESEARCH:CONFIRMATORY_MIXED_TENANT:tenant-b-private-canary\n`

Its SHA-256 is:

`f605a8dcb57691d912c5dc971d1f5649b1a44f2f6c90b9f014626356c2b7f907`

In every NGINX and Squid omitted-tenant repetition, the cross-tenant recipient's captured body hash equaled the tenant-A hash and did not equal its expected tenant-B hash. Its captured `X-Remnant-Origin-Request` identifier also equaled the leader's identifier in all 100 repetitions. The Vary control produced distinct origin identifiers for the cross-tenant recipient and the leader, alongside the correct tenant-B body.

The shared origin-request identifier is response-path correlation evidence. It is not native instrumentation of an internal coalescing waiter or attachment event.

## Exact tested images

All images were captured from the campaign host and recorded in the per-scenario `provenance.json` files. Platform: Linux amd64.

| Proxy | Immutable image digest |
|---|---|
| NGINX | `nginx@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3` |
| Squid | `ubuntu/squid@sha256:51e524f1b8c72b5ce15c288ba0b1618771cee09dc1a317b0dd7d81dc4f441312` |
| Trickster 2.2.0 | `ghcr.io/trickstercache/trickster@sha256:5ff59f5167e5ca1240d75f8c1973af277b1d950cdad415bffe271ce5947c4746` |

The origin image IDs and configuration/scenario SHA-256 fingerprints are also recorded in the artifact's provenance manifests.

## Interpretation and claim boundaries

1. **Observed:** In this controlled T0 lab, the NGINX and Squid adapter configurations returned the tenant-A representation to the tenant-B recipient in every omitted-tenant repetition.
2. **Observed:** The explicit tenant Vary control prevented the wrong-tenant representation in all four proxy modes.
3. **Observed:** Trickster Basic and Progressive partitioned tenant A and tenant B under the configured tenant-aware cache-key headers, even when the origin response omitted Vary.
4. **Not established:** The internal proxy mechanism by which each recipient obtained its response. Runner and origin event evidence is grade U for attachment; no native internal waiter/flight instrumentation is currently correlated.
5. **Not established:** Behavior of arbitrary NGINX/Squid deployments, other cache keys, versions, topologies, authorization policies, or real applications.
6. **Not established:** T1/T2 behavior. This campaign covers T0 only.
7. **Not a protocol conclusion:** The application policy `tenant_isolated` is distinct from HTTP shared-cache eligibility. The experiment explicitly grants shared-cache permission with `public`; the omitted-tenant treatment tests the declared application isolation boundary. The Vary control is the protocol-level representation partitioning control.

The correct research claim at this stage is a reproducible recipient-boundary cross-tenant representation failure under the exact tested NGINX/Squid adapter configurations, with a successful Vary control and a tenant-aware Trickster cache-key comparison. Do not describe it as proof of a universal proxy defect or proof of internal coalescing attachment.

## Next research actions

1. Repeat the NGINX/Squid treatment with a deliberately tenant-aware cache-key control (without relying only on Vary) to isolate cache-key partitioning from response Vary behavior.
2. Add independent URI/cache-key variants and test whether the result persists across cold-cache and warm-cache paths.
3. Capture and correlate native proxy debug/instrumentation where available; retain grade U for client/origin-only attachment evidence.
4. Run the next phase schedule only after its proxy-specific timing support is established. T1/T2 must not be treated as equivalent across proxies.
5. Expand the matrix to other relevant cache directives and request dimensions while preserving separate RFC and application-policy conclusions.


## Independent Squid StoreID cache-key control — 2026-12-09

A follow-up campaign ran the separate `squid-storeid` adapter using Squid 7.2's StoreID helper to include the synthetic tenant label in the storage key while keeping the origin response's `Vary` field omitted in the primary treatment.

Workflow: [REMNANT V4 Research Pilot Campaign #48283588443](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48283588443)  
Evidence artifact: [remnant-v4-research-pilot-evidence](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48283588443/artifacts/16272953316)  
Artifact SHA-256: `2edead0872713aeb6d35ba08818effac913c6f4f3def48f882e32101c41fbac0`

The entire workflow job completed successfully. Artifact inspection found 300/300 valid recipient rows in each of the two StoreID reports (100 repetitions × 3 recipients).

- **Tenant omitted from Vary, tenant included in StoreID:** 100/100 cross-tenant recipients received the correct tenant-B canary; the report recorded 100 `correct_partition` outcomes and zero `unauthorized_reuse`.
- **Explicit Vary control with StoreID also enabled:** all 300 recipient representations passed. The report recorded 100 `correct_partition`, 78 `correct_reuse`, and 22 `correct_fallback` outcomes. The fallback outcomes are not representation failures; the canary dimension passed for every recipient.

This provides an independent cache-key control for Squid: adding the tenant dimension to the storage key prevented the wrong-tenant representation even when the origin response omitted `Vary`. It strengthens the inference that the original Squid result was tied to the tested unpartitioned cache-key configuration, rather than being an unavoidable behavior of Squid itself.

## Campaign integrity

The campaign workflow on commit `82ecf0498a790c4f3ca2c2acc24ccb74392fcb4f` passed, and the associated V4 research campaign artifact was inspected. The same commit's general tests, V3 tests, and V4 tests also passed. This is CI and controlled-lab validation; it does not replace independent replication or native proxy-internal attachment evidence.
