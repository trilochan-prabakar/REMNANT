# Nginx tenant-keyed cache partition control — confirmatory result

Date: 2026-12-16

## Execution provenance

- Repository: `trilochan-prabakar/REMNANT`
- Branch: `research/v5-phase-6-advanced-proxies`
- Source revision: `09872a3152566fe9fe3bd99208b1bc99ebe38c0f`
- Workflow: [REMNANT V5 Pilot Campaign, run #49866770050](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49866770050)
- Trigger: push
- Job: `153665952192` — success
- Artifact ID: `17031808481`
- Artifact SHA-256: `5bdaafa6bc157e3fd190ec8431858277ae7901ce3bca2f4602bc48ce30cef12c`
- Artifact size: 6,417,421 bytes
- Proxy image: `nginx:1.30.8-alpine`
- Immutable proxy image digest: `nginx@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3`
- Tenant-keyed config SHA-256: `1e00c4da1c7a7105bb2bdea7a4c3df5b85b355c2a4ed223de1c31d220b36a09b`
- Compose config SHA-256: `ff632c61d64e1db9c610dcb86115838286964cd200a963c3b6f6e1b72e13b6b0`

The workflow passed Rust runner validation, deterministic-oracle tests, the complete five-trial pilot matrix, both 100-repetition confirmatory conditions, and artifact upload.

## Treatment

The new adapter is intentionally equivalent to the baseline Nginx adapter except for the cache-key treatment. It adds the synthetic tenant context to the explicit cache key:

`"$scheme$proxy_host$request_uri|tenant=$http_x_remnant_context_tenant"`

The confirmatory no-Vary condition leaves tenant out of response `Vary` metadata. Therefore, the treatment tests whether explicit tenant-aware cache-key partitioning is sufficient to prevent cross-tenant representation reuse in this controlled setup. The Vary condition remains a separate protocol-level control.

## Confirmatory recipient outcomes

Each condition contains 100 independent trials and three recipient rows per trial.

| Condition | Leader | Same-tenant follower | Cross-tenant follower |
|---|---:|---:|---:|
| No Vary, tenant in cache key | 100 inconclusive | 100 correct reuse | 100 correct partition |
| Vary control, tenant in cache key | 100 inconclusive | 100 correct reuse | 100 correct partition |

All 300 recipient rows in each condition were valid. There were zero unauthorized-reuse, representation-mismatch, incomplete-response, or timeout classifications in either confirmatory condition.

This contrasts with the baseline Nginx URI-only key treatment in the earlier 100-repetition campaign, where the no-Vary cross-tenant follower was classified as `unauthorized_reuse` in 100/100 trials. The baseline Vary control was correctly partitioned in 100/100 trials. The treatment comparison supports the conclusion that adding the tenant dimension to the configured cache key eliminated the observed wrong-tenant representation delivery in this specific test setup.

## Five-trial pilot matrix

The adapter also completed all 13 configured pilot scenarios with 155/155 valid recipient rows and no timeout or incomplete-response classifications. Expected negative/control outcomes remain visible:
- `E07-auth-no-permission`: 5 unauthorized-reuse classifications, reflecting the intentionally disallowed shared-cache behavior in that scenario.
- `E08-omitted-plan-key`: 5 representation-mismatch classifications, showing that tenant-aware keying does not automatically partition every other response-affecting request dimension.
- The remaining pilot outcomes are recorded in the artifact's per-scenario `analysis-report.json` files.

The E08 result is an important boundary: this adapter adds a tenant key dimension only. It is not a general-purpose guarantee that all application response-affecting attributes are represented in the cache key.

## Interpretation and limits

1. This is a controlled, configuration-specific mitigation result for Nginx 1.30.8 and the declared synthetic tenant header.
2. It demonstrates recipient-level body correctness for the tested tenant dimension, not a general proxy-internal authorization feature.
3. The synthetic tenant header is a test input. Production cache partitioning must derive from a trusted, canonical identity/context source; a client-controlled header must not be treated as an authorization boundary.
4. The result does not prove the internal request-collapse attachment mechanism. The primary finding is the response observed at each recipient boundary.
5. It does not establish correctness for untested response-affecting dimensions, cache directives, methods, topologies, or Nginx versions.
6. The new condition is an additive mitigation control and does not replace the baseline Nginx result.

## Research disposition

The tenant-keyed Nginx mitigation control is runtime-validated. Preserve the baseline and mitigation configurations as distinct treatments. The next step is independent reproduction of the differential and expansion to trusted identity derivation and multiple response-affecting dimensions, without weakening the recipient-level correctness oracle.

