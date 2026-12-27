#!/bin/sh
# REMNANT V4 Research lab-only Squid StoreID helper.
# Input protocol (concurrency=0): URL [extras]
# store_id_extras supplies the synthetic tenant header as the sole extra.
# Never use untrusted/raw credentials as StoreID components.
while IFS=' ' read -r request_url tenant _rest; do
    if [ -z "$request_url" ]; then
        printf 'BH\n'
        continue
    fi
    case "$tenant" in
        tenant-a|tenant-b)
            printf 'OK store-id="%s|%s"\n' "$request_url" "$tenant"
            ;;
        *)
            # Missing or unexpected tenant context is partitioned away from
            # both known tenants rather than falling back to the bare URL.
            printf 'OK store-id="%s|__missing_tenant__"\n' "$request_url"
            ;;
    esac
done
