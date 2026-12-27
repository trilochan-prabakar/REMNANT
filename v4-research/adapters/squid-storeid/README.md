# REMNANT V4 Research — Squid StoreID Tenant-Key Control

This is a separate Squid 7.2 adapter treatment used to test a tenant-aware cache storage key independently of response `Vary`.

## Design

- Image: `ubuntu/squid:7.2-26.04_stable`.
- Collapsed forwarding: enabled.
- StoreID helper: Squid 7's documented `store_id_program` interface.
- `store_id_extras` passes only `X-Remnant-Context-Tenant` to the helper.
- The helper returns a storage key composed of the request URL and tenant label.
- Unknown/missing tenant labels are assigned a separate `__missing_tenant__` key rather than falling back to the unpartitioned URL.
- `store_id_bypass off` avoids silently bypassing the critical helper when helper capacity is exhausted.
- `concurrency=0` is deliberate: the helper uses Squid's single-request line protocol and does not implement channel IDs.

The helper accepts only the synthetic labels `tenant-a` and `tenant-b` as named tenants. It does not inspect or log Authorization, Cookie, principal or credential values. This is a lab control, not a production-ready general-purpose StoreID policy.

## Run

From this directory:

```bash
docker compose -f compose.yaml config --quiet
docker compose -f compose.yaml up --build -d
docker compose -f compose.yaml ps
```

Proxy: `http://127.0.0.1:3128`  
Origin control: `http://127.0.0.1:8099`

Run the confirmatory campaign using the same two scenarios as the baseline Squid adapter. The omitted-Vary scenario should partition by StoreID tenant while the Vary scenario remains an independent protocol control.

## Safety and limitations

This helper changes the storage key, not the origin URL. A wrong StoreID can cause cross-recipient cache contamination, so the helper is intentionally small, deterministic, fail-partitioning for unknown tenant values, and covered by a live campaign before any conclusion is accepted. The cache volume must be cold-reset between treatment changes.

The StoreID helper interface and header extraction are documented by Squid 7:
- `store_id_program`: https://www.squid-cache.org/Doc/config/store_id_program/
- `store_id_extras`: https://www.squid-cache.org/Doc/config/store_id_extras/
- `store_id_children`: https://www.squid-cache.org/Doc/config/store_id_children/
