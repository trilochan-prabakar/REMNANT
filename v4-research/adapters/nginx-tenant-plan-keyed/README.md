# REMNANT V5 — Nginx tenant-and-plan-keyed control

This additive adapter tests explicit cache-key partitioning across two response-affecting request dimensions.

- Image: `nginx:1.30.8-alpine`.
- Same origin, runtime topology, cache directives and port assignments as the baseline and tenant-keyed Nginx adapters.
- Cache key adds both `X-Remnant-Context-Tenant` and `X-Remnant-Context-Plan`.
- The E08 omitted-plan-key pilot is the discriminating condition: tenant-only keying should continue to show a plan representation mismatch, while tenant-plus-plan keying should partition the basic and premium variants.
- Confirmatory mixed-tenant scenarios keep plan constant and check that tenant isolation is preserved.
- This is a controlled synthetic configuration, not a production-ready authorization boundary. Every response-affecting dimension must be derived from trusted canonical context and deliberately represented in the cache key or appropriate Vary metadata.
