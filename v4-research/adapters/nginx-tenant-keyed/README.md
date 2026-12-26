# REMNANT V5 — Nginx tenant-keyed control

This adapter is an additive mitigation control for the T0 cross-tenant confirmatory campaign.

- Image: `nginx:1.30.8-alpine`.
- It is otherwise equivalent to the baseline Nginx adapter.
- The only intended cache-key treatment change is the addition of `$http_x_remnant_context_tenant` to `proxy_cache_key`.
- The paired no-Vary scenario tests whether explicit tenant keying alone prevents cross-tenant representation reuse.
- The Vary scenario remains a separate protocol-level representation control.
- This is a synthetic lab configuration, not a recommendation to use an unvalidated tenant header as a production security boundary. Production keying must use a trusted, canonical identity source.

The campaign is run sequentially after the baseline Nginx adapter, reusing its loopback ports only after the baseline containers are stopped.
