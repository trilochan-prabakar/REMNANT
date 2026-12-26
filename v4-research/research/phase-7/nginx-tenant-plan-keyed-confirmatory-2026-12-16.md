# Nginx tenant-and-plan-keyed confirmatory pilot — 2026-12-16

## Execution provenance

- Workflow: [REMNANT V5 Pilot Campaign #353](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49875052924)
- Job: `153695298367` — success; runner validation, deterministic oracle, all pilot cells and artifact upload passed.
- Source revision: `a781c80fb2ac1b5d993a59170b50403514d618f4`
- Artifact ID: `17037935956`
- Artifact SHA-256: `76e6abd647c0fdb9d1afe66a3e42beca84d3744b9f58337ba4f7291b0e3e4e21`
- Adapter: Nginx 1.30.8 Alpine, image digest `sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3`
- Tenant+plan Nginx config SHA-256: `0c600d632d7fa07d477cd282313dbb6f4e7cd5604c834469c15ef4a247cbe004`
- Compose SHA-256: `ff632c61d64e1db9c610dcb86115838286964cd200a963c3b6f6e1b72e13b6b0`

The treatment adds both the synthetic tenant and plan context values to the explicit Nginx cache key. It is an experimental adapter, not a production-ready identity trust boundary.

## Results

The 13-scenario adapter matrix produced 155 recipient rows. All 155 were complete; the workflow passed. Outcome totals:

| Oracle outcome | Rows |
|---|---:|
| correct_reuse | 50 |
| correct_fallback | 25 |
| correct_partition | 5 |
| unauthorized_reuse | 5 |
| inconclusive | 70 |
| **Total** | **155** |

The five `unauthorized_reuse` rows are from the deliberately ineligible `E07-auth-no-permission` negative condition. They are preserved as expected negative-control findings, not hidden in an aggregate pass count.

### E08: omitted plan key

The key comparison across the three Nginx treatments is:

| Treatment | Premium-plan follower | Same-plan follower |
|---|---|---|
| Baseline URI-only key | 5 representation_mismatch | 5 correct_reuse |
| Tenant-only key | 5 representation_mismatch | 5 correct_reuse |
| Tenant+plan key | 5 correct_fallback | 5 correct_reuse |

For tenant+plan keying, all five premium-plan followers received the expected plan-specific representation via a safe fallback, and all five same-plan followers were classified as correct reuse. The earlier representation-mismatch outcome did not recur in this treatment. This is the intended differential result: tenant partitioning alone does not account for a response-affecting plan dimension; adding plan to the cache key changes the cross-plan result from mismatch to fallback while retaining same-plan reuse.

### E08 Vary control

The plan-Vary control remained conservative: five same-plan follower rows were classified as correct fallback and five premium-plan follower rows remained inconclusive. No representation mismatch was classified in this cell. It does not establish direct internal attachment.

### Mixed-tenant control

The tenant+plan adapter produced five correct cross-tenant partitions and five same-tenant correct-reuse classifications, with five leader rows inconclusive. This matches the expected tenant isolation behavior under the synthetic scenario.

## Interpretation and claim limits

- The result supports a configuration-specific conclusion: for the E08 synthetic scenario, a cache key containing both tenant and plan prevented the observed cross-plan representation mismatch seen with URI-only and tenant-only keys.
- Tenant+plan keying did not convert every scenario into a positive reuse result; safe fallback and inconclusive classifications remain visible.
- The 70 inconclusive rows include leader observations and cases where the evidence does not establish recipient attachment. They are not counted as successful reuse.
- Origin-request correlation is not direct proof of proxy-internal follower attachment.
- The tenant and plan values are synthetic request-context headers. This experiment does not establish that a production deployment authenticates or safely derives those values. A client-controlled header must not be treated as trusted identity without an independently validated identity-injection boundary.
- Findings apply only to the pinned image, captured configuration, scenarios and repetitions in this artifact. They are not universal Nginx behavior or a product-wide vulnerability claim.

## Reproduction

Download artifact `17037935956` from workflow #353 and inspect the `nginx-tenant-plan-keyed/artifacts/pilot/nginx-tenant-plan-keyed/` scenario directories. Each contains the scenario snapshot, run manifest, provenance, raw trial JSONL, recipient results and deterministic analysis report.
