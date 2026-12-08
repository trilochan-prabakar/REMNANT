# REMNANT V5 Proxy Adapters

Adapters are version- and configuration-specific. A directory is not considered research-validated merely because its proxy starts.

## Acceptance contract

Every adapter must provide a pinned version and, before a research campaign, a captured immutable image digest, reproducible configuration, startup/readiness/reset/stop procedures, explicit cache-key and directive behaviour, supported/unsupported phases, native evidence parser or explicit C/U limitation, controls, integration tests and regression fixtures.

| Adapter | Mechanism | Integration CI | Research capability status | Attachment evidence |
|---|---|---|---|---|
| NGINX | proxy_cache_lock / single cache-element population | Passed | E01–E10 pending | C/U only |
| Squid | collapsed_forwarding | Passed | E01–E10 pending | C/U pending native-log correlation |
| Trickster | basic/progressive collapsed forwarding | Passed (run [48073554118](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48073554118)) | E01–E10 pending | C/U pending |

All three adapter smoke workflows have passed, but the Phase 1 capability registry remains a design baseline until exact versions/configurations pass actual coalescing and eligibility experiments. Trickster's tag is version-pinned; its immutable platform-specific image digest is not yet recorded. Use synthetic data and isolated lab traffic only.

## Campaign provenance capture

Install the provenance CLI once from the repository root:

~~~bash
python -m pip install -e "v5/analysis-python"
~~~

Start the selected adapter with Docker Compose and capture provenance **after the images have been pulled/built and before the trial begins**. Run the corresponding command from that adapter's directory. The local origin image ID is recorded separately from registry digests; do not label a local image ID as a registry digest.

NGINX:

~~~bash
mkdir -p artifacts/nginx-e10
origin_image="$(docker compose -f compose.yaml images -q origin)"
remnant-provenance \
  --source-root ../../.. \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --config compose.yaml --config nginx.conf \
  --proxy-image nginx:1.30.8-alpine \
  --origin-image "$origin_image" \
  --output artifacts/nginx-e10/provenance.json
~~~

Squid:

~~~bash
mkdir -p artifacts/squid-e10
origin_image="$(docker compose -f compose.yaml images -q origin)"
remnant-provenance \
  --source-root ../../.. \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --config compose.yaml --config squid.conf \
  --proxy-image ubuntu/squid:7.2-26.04_stable \
  --origin-image "$origin_image" \
  --output artifacts/squid-e10/provenance.json
~~~

Trickster (capture both independent modes):

~~~bash
mkdir -p artifacts/trickster-basic artifacts/trickster-progressive
origin_image="$(docker compose -f compose.yaml images -q origin)"
remnant-provenance \
  --source-root ../../.. \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --config compose.yaml --config trickster-basic.yaml \
  --proxy-image ghcr.io/trickstercache/trickster:2.2.0 \
  --origin-image "$origin_image" \
  --output artifacts/trickster-basic/provenance.json
remnant-provenance \
  --source-root ../../.. \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --config compose.yaml --config trickster-progressive.yaml \
  --proxy-image ghcr.io/trickstercache/trickster:2.2.0 \
  --origin-image "$origin_image" \
  --output artifacts/trickster-progressive/provenance.json
~~~

Keep each provenance file beside that run's Rust run-manifest.json, recipient results and event streams. The utility hashes the exact scenario/config files and records the source revision, runtime and Docker-observed image metadata. If Docker reports no RepoDigests, the manifest explicitly records that the immutable registry digest was not captured; resolve this before treating the campaign as reproducible. A manifest does not establish proxy-internal follower attachment.

The sample E10 scenario is a negative/control scenario. It is not a substitute for the homogeneous eligible and mixed-cohort pilot controls required by the Phase 1 protocol.
