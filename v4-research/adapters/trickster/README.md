# REMNANT V4 Research — Trickster Adapter

## Pinned target

- Image: `ghcr.io/trickstercache/trickster:2.2.0`.
- Origin: REMNANT V4 Research Go controlled origin.
- Two independent Trickster instances are configured from the same release:
  - Basic collapsed forwarding: host port `8480`.
  - Progressive collapsed forwarding: host port `8482`.
- Each instance has an isolated in-memory cache and an explicit cache-key header list.
- `experiment_id` is explicitly included in `cache_key_params`; Trickster does not include arbitrary query parameters in the cache key by default. This prevents one trial's cached object from satisfying the next trial's cold-origin gate.
- CI run [48073554118](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48073554118) passed on December 8, 2026. Both basic and progressive instances started and passed route smoke checks.
- The workflow did not emit an image digest or artifact. The immutable platform-specific digest remains **not captured**; resolve it and place it in each campaign manifest before research runs.

Configuration syntax is based on the official Trickster v2.2.0 example and collapsed-forwarding documentation:
- https://github.com/trickstercache/trickster/blob/v2.2.0/examples/conf/simple.reverseproxycache.yaml
- https://github.com/trickstercache/trickster/blob/v2.2.0/docs/collapsed-forwarding.md
- https://github.com/trickstercache/trickster/blob/v2.2.0/docs/access-logs.md

## Start

```bash
docker compose -f compose.yaml config --quiet
docker compose -f compose.yaml up --build -d
docker compose -f compose.yaml ps
```

The origin control API is loopback-published at `127.0.0.1:8189`. Basic and progressive proxy listeners are loopback-published at `127.0.0.1:8480` and `127.0.0.1:8482`. Origin data-plane traffic remains on the internal backend network.

## Smoke test

```bash
python smoke_test.py
```

The test creates one synthetic `no-store` response and checks the route and response marker through both instances. This validates routing and configuration loading only. It does not prove collapsed forwarding.

## Run experiments

Basic mode:

```bash
cargo run --manifest-path ../../runner-rust/Cargo.toml -- run \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --proxy-url http://127.0.0.1:8480 \
  --origin-control-url http://127.0.0.1:8189 \
  --output-dir ./artifacts/trickster-basic
```

Progressive mode:

```bash
cargo run --manifest-path ../../runner-rust/Cargo.toml -- run \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --proxy-url http://127.0.0.1:8482 \
  --origin-control-url http://127.0.0.1:8189 \
  --output-dir ./artifacts/trickster-progressive
```

The E10 example is a negative/control scenario, not evidence of safe eligible coalescing.

## Configuration and safety

- Both modes use the official `reverseproxycache` backend and `proxycache` path handler.
- Progressive mode is explicitly configured with `collapsed_forwarding: progressive`; basic mode is explicitly configured as `basic`.
- The synthetic tenant, principal, policy and credential context headers plus Accept-Language are included in the cache key for this initial configuration. An intentionally omitted-key configuration must be a separate, clearly labelled experimental treatment.
- Trickster documents refusal of collapse for non-GET/HEAD, non-200 responses, `private` or `no-store`, `Set-Cookie`, unsafe Authorization, `Vary: *` or Vary headers absent from `cache_key_headers`, event streams and responses above the configured object limit.
- Do not weaken these safeguards for a positive result. A refusal is a meaningful outcome.
- Access logs use JSON and must be inspected to ensure no synthetic credential/header values are exposed in the selected version's output.
- Basic and progressive instances have separate cache state; never compare them without recording their separate cold/warm state.

## Phase interpretation

Basic forwarding is expected to waitlist followers until the cache object is populated. Progressive forwarding is intended to stream the in-flight object to simultaneous requests. T0/T1/T2 support is a research hypothesis until observed against this exact version/configuration. The client-visible first-byte/chunk observations do not, by themselves, prove internal attachment.

## Reset and stop

```bash
docker compose -f compose.yaml down -v
```

This removes both Trickster containers and their ephemeral in-memory caches.

## Validation status

Initial configuration and smoke test are committed. Trickster 2.2.0 basic and progressive CI integration smoke checks passed (run [48073554118](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48073554118)). Exact immutable image digest capture and E01–E10 research capability validation remain pending. The smoke result is not evidence that followers attached to an in-flight response.
