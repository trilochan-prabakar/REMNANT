# REMNANT V4 Research — NGINX Adapter (Initial Lab Integration)

## Pinned target

- NGINX OSS: `nginx:1.30.8-alpine` (version-pinned tag; resolve and record immutable digest before research campaigns).
- Origin: REMNANT V4 Research Go controlled origin built from this repository.
- Cache mechanism: `proxy_cache_lock` for one cache-element population.
- Delivery: buffered response; no progressive T1/T2 follower streaming claim.

## Start

From this directory:

```bash
docker compose -f compose.yaml up --build -d
docker compose -f compose.yaml ps
```

The proxy is exposed only on `127.0.0.1:8080`. The origin control plane is exposed only on `127.0.0.1:8089`; the origin data plane is reachable only over the private backend network. The origin control and proxy frontend use separate bridge networks, while the proxy and origin share only the internal backend network.

## Smoke test

```bash
python smoke_test.py
```

This verifies the proxy-to-origin route and response capture. It is not a coalescing or correctness experiment.

## Run the phase-controlled runner

```bash
cargo run --manifest-path ../../runner-rust/Cargo.toml -- run \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --proxy-url http://127.0.0.1:8080 \
  --origin-control-url http://127.0.0.1:8089 \
  --output-dir ./artifacts/nginx-e10
```

The sample E10 declares a private response and tenant isolation; it is a negative/control scenario, not evidence of safe eligible coalescing.

## Configuration contract

- Cache key is scheme, upstream host and request URI; synthetic tenant/principal headers are deliberately excluded for the omitted-key experiment.
- Do not add `proxy_ignore_headers` for Cache-Control, Set-Cookie or Vary.
- `proxy_cache_lock_timeout` and `proxy_cache_lock_age` may permit a waiting request to go upstream; record exact values.
- Access logs record cache status and origin request ID, never Authorization/Cookie values.
- Shared origin IDs and cache status are not direct proof of follower attachment.
- This configuration is buffered; T1/T2 progressive support is not asserted.

## Reset and stop

```bash
docker compose -f compose.yaml down -v
```

This removes the lab's cache volume. Start again to obtain cold cache state.

## Validation status

Implementation is committed. CI smoke verification must pass before this adapter is marked validated. Research capability validation against E01–E10 remains pending. Attachment evidence remains C/U without native correlated instrumentation.
