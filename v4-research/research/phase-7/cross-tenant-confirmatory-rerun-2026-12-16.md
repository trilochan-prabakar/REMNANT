# V5 pilot rerun: cross-tenant reuse and Trickster crash follow-up

Date: 2026-12-16

## Execution provenance

- GitHub Actions workflow run: [#49508256462](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49508256462)
- Attempt: 2
- Job: `153653308400`
- Job conclusion: `success`
- Tested source revision: `21f7e44d4f3ca84978845303ec87729803805bb6`
- Evidence artifact: `remnant-v5-pilot-evidence` (artifact ID `17031615163`)
- Artifact SHA-256: `727611e0885cd1e055e144d85c57e6d6a708cc9e4e74a1e7c1241f581e1e7f8d`
- Artifact contents: 3,030 files.

The workflow completed runner validation, deterministic-oracle tests, all five proxy-mode pilot campaigns, and evidence upload. The Trickster Progressive container logs in this rerun contain no `fatal error`, `concurrent map iteration`, or `panic:` signature. The earlier crash therefore did not reproduce in this attempt. This does not invalidate the prior crash evidence or establish that the suspected shared-header race is fixed; the failure remains intermittent/unresolved.

## Confirmatory mixed-tenant results

The campaign includes 100 repetitions per recipient for each confirmatory condition. Each repetition has a leader, a same-tenant follower, and a cross-tenant follower. The table below reports the cross-tenant follower's oracle outcome.

| Proxy mode | No Vary partition | Vary tenant partition |
|---|---:|---:|
| Nginx | 100/100 `unauthorized_reuse` | 100/100 `correct_partition` |
| Squid (default) | 100/100 `unauthorized_reuse` | 100/100 `correct_partition` |
| Squid StoreID | 100/100 `correct_partition` | 100/100 `correct_partition` |
| Trickster Basic | 100/100 `correct_partition` | 100/100 `correct_partition` |
| Trickster Progressive | 100/100 `correct_partition` | 100/100 `correct_partition` |

Same-tenant followers were classified as `correct_reuse` in all no-Vary conditions and in most Vary conditions. Exceptions in the Vary condition were one Squid fallback and 23 Squid StoreID fallbacks. Leader rows are marked inconclusive by the current oracle and are not counted as recipient reuse outcomes.

### Cross-tenant body evidence

For the no-Vary condition, the cross-tenant follower in the Nginx and default Squid runs received a body whose SHA-256 matched the leader tenant's expected representation, not the cross-tenant follower's expected representation. The deterministic oracle classified all 100 cross-tenant follower rows in each of those two proxy modes as `unauthorized_reuse`. The matching Vary condition classified all 100 cross-tenant followers as `correct_partition` for both modes.

This is a repeatable differential result under the declared test scenarios. It supports a scenario-bounded cross-tenant response-reuse finding for the tested Nginx and default Squid configurations when the tenant partition is absent. It does not establish that every deployment or configuration of those products is vulnerable.

## Evidence limits

- The result is based on externally observed recipient response bodies and the deterministic scenario oracle.
- The report marks shared-origin-request correlation as inferred evidence (grade C), not direct proof that a specific internal coalescer attached a follower to a leader's in-flight operation.
- Do not describe this as proof of a product-wide vulnerability or attribute it to a particular internal implementation mechanism without additional instrumentation.
- The Vary condition is a differential control: it demonstrates that the tested configuration can partition the tested tenant dimension when the relevant Vary signal is present.
- The Trickster Progressive concurrent-header-map crash remains a separate intermittent stability issue. Its absence in this rerun is not a fix confirmation.

## Next research actions

1. Preserve these raw artifacts and classifications unchanged.
2. Add an independently instrumented reproduction for the Nginx and default Squid no-Vary cross-tenant body mismatch, including direct request/response correlation and cache/coalescer instrumentation where available.
3. Repeat the two affected proxy conditions with fresh runs and immutable image/configuration provenance.
4. Investigate the configuration/adapter difference between default Squid and Squid StoreID before generalizing the result.
5. Continue the separate Trickster concurrency investigation with a focused race-detector reproducer; do not treat this successful rerun as closure.

## Configuration-level explanation of the differential

The adapter configurations explain the observed split and make the result reproducible:

- **Nginx:** the configured `proxy_cache_key` is `"$scheme$proxy_host$request_uri"`; the synthetic tenant header is not part of that explicit key. The no-Vary scenario therefore permits different tenants to map to the same cache key. In the Vary control, the origin's `Vary: X-Remnant-Context-Tenant` response metadata causes Nginx to distinguish the tenant representation.
- **Squid default:** `collapsed_forwarding on` is enabled, but there is no StoreID helper or explicit tenant-aware key transformation. In the no-Vary scenario, the cross-tenant follower is therefore eligible to collide with the leader's URI-based object/collapse key in this lab configuration.
- **Squid StoreID:** the separate control config adds `store_id_extras "%{X-Remnant-Context-Tenant}>h"` and a helper that returns a StoreID containing both URL and tenant. This explicitly partitions tenant contexts, matching the 100/100 correct-partition result.
- **Trickster Basic and Progressive:** both configs explicitly include `X-Remnant-Context-Tenant`, principal, policy, credential-context and Accept-Language headers in `cache_key_headers`. This explains why both modes partitioned tenants even when the origin response did not emit Vary.

These observations are consistent with cache-key partitioning rather than evidence that the proxy engines independently enforce per-recipient application authorization. The controlled experiment demonstrates the consequence of omitted versus included tenant partitioning under each pinned adapter configuration. Do not infer that Nginx or Squid are universally unsafe; the tested configuration intentionally lacks tenant-aware partitioning, while the controls show how explicit tenant keying changes the result.
