# REMNANT V4 Research — Proxy Adapters

Adapters are version- and configuration-specific. A directory is not considered research-validated merely because its proxy starts.

## Acceptance contract

Every adapter must provide a pinned version and, before a research campaign, a captured immutable image digest, reproducible configuration, startup/readiness/reset/stop procedures, explicit cache-key and directive behaviour, supported/unsupported phases, native evidence parser or explicit C/U limitation, controls, integration tests and regression fixtures.

| Adapter | Mechanism | Integration CI | Evidence-backed research status | Attachment evidence |
|---|---|---|---|---|
| NGINX 1.30.8 | proxy_cache_lock / single cache-element population | Passed | T0 tenant-canary confirmatory treatment reproduced wrong-tenant reuse when tenant was omitted from key/Vary; explicit Vary control partitioned correctly. Strict T1/T2 schedule validation pending. | C/U only |
| Squid 7.2 | collapsed_forwarding | Passed | T0 tenant-canary confirmatory treatment reproduced wrong-tenant reuse when tenant was omitted from key/Vary; explicit Vary and StoreID key-partition controls passed. T1/T2 are outside the documented collapse window. | C/U; native attachment not established |
| Trickster 2.2.0 Basic | basic collapsed forwarding | Passed | T0 tenant-canary treatment and explicit Vary control partitioned correctly in the tested cache-key configuration. Strict T1/T2 matrix pending. | C/U; no native Basic attachment instrumentation |
| Trickster 2.2.0 Progressive | progressive collapsed forwarding | Passed (smoke run [48073554118](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48073554118)) | Phase 20: 30-repetition mixed and all-ineligible T2 cells passed; mixed same-tenant reuse and cross-tenant partition reproduced 30/30. Phase 19 separately captured heterogeneous AddClient call-site registration in five instrumented trials. | Direct AddClient call-site registration (Phase 19 only); registration is not complete-delivery proof |
| Varnish 9.1.0 | busy objects / waiting lists / Hit-For-Miss | Route smoke and immutable digest passed | Five-trial E01–E08 pilot, 100-trial T0 confirmatory controls, and T1/T2 schedule probes wired; campaign audit pending. | C for VSL request/backend correlation; no direct waiter identity |
| ATS 10.2.1 | read-while-writer / open-read-retry / write-lock retry | Route smoke and immutable digest passed | Phase 20: 30-repetition mixed and all-ineligible E10 cells passed at T1 and T2; eligible same-tenant follower used correct fallback, all cross-tenant followers partitioned correctly. | C/U from cache metrics and client/origin correlation; no native follower-registration claim; Phase 20 ATS native cache log was empty |

The initial Phase 5 adapter smoke workflows have passed, and the T0 tenant-canary confirmatory experiments now provide configuration-specific eligibility and representation evidence for NGINX, Squid, Trickster Basic and Trickster Progressive; the independent Squid StoreID control is also recorded. The Phase 1 capability registry remains provisional until the broader E01–E10 matrix and strict T1/T2 schedule gates are reconciled with audited artifacts. Immutable image digests are recorded in the relevant confirmatory and instrumented provenance artifacts; always use the per-run manifest rather than assuming a tag is immutable. Use synthetic data and isolated lab traffic only.

## Campaign provenance capture

Install the provenance CLI once from the repository root:

~~~bash
python -m pip install -e "v4-research/analysis-python"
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

## One-command provenance + experiment launch

For an actual campaign, prefer the shared launcher. It captures `provenance.json` into the output directory **before** invoking the Rust runner, so the provenance and runner evidence are colocated. It does not start or reset Docker services: first build/start the chosen adapter using its documented Compose procedure, then run the launcher from that adapter directory.

Install the CLI from the repository root:

~~~bash
python -m pip install -e "v4-research/analysis-python"
~~~

NGINX:

~~~bash
../run-campaign.sh \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --proxy-url http://127.0.0.1:8080 \
  --origin-control-url http://127.0.0.1:8089 \
  --proxy-image nginx:1.30.8-alpine \
  --config compose.yaml --config nginx.conf \
  --output-dir artifacts/nginx-e10
~~~

Squid:

~~~bash
../run-campaign.sh \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --proxy-url http://127.0.0.1:3128 \
  --origin-control-url http://127.0.0.1:8099 \
  --proxy-image ubuntu/squid:7.2-26.04_stable \
  --config compose.yaml --config squid.conf \
  --output-dir artifacts/squid-e10
~~~

Trickster basic and progressive are separate campaigns and must use separate output directories:

~~~bash
../run-campaign.sh \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --proxy-url http://127.0.0.1:8480 \
  --origin-control-url http://127.0.0.1:8189 \
  --proxy-image ghcr.io/trickstercache/trickster:2.2.0 \
  --config compose.yaml --config trickster-basic.yaml \
  --output-dir artifacts/trickster-basic

../run-campaign.sh \
  --scenario ../../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --proxy-url http://127.0.0.1:8482 \
  --origin-control-url http://127.0.0.1:8189 \
  --proxy-image ghcr.io/trickstercache/trickster:2.2.0 \
  --config compose.yaml --config trickster-progressive.yaml \
  --output-dir artifacts/trickster-progressive
~~~

The launcher obtains the local origin image ID from Compose and passes it to the provenance utility. Missing registry digests remain explicitly missing; the launcher does not silently treat an image ID or mutable tag as an immutable digest. The included E10 example remains a negative/control scenario, not a substitute for the required eligible-cohort pilots.


## Phase 6 research workflow

The Phase 6 workflow runs five-repetition E01–E08 pilot cells and 100-repetition T0 tenant-canary/Vary controls for Varnish and ATS. It separately runs ATS open-read-retry with read-while-writer disabled, plus T1/T2 schedule probes. Varnish VSL request/backend links are parsed conservatively as grade C; ATS cache metrics and origin/client correlations do not establish internal waiter attachment. Workflow success is not itself a research conclusion: download and audit the recipient-level reports and raw evidence before changing the capability registry to a validated state.
