# REMNANT

<p align="center">
  <strong>Stateful Cache–Authorization Consistency Testing Framework</strong><br>
  A controlled experiment for testing whether a cached protected response remains available after origin authorization is revoked.
</p>

<p align="center">
  <a href="https://github.com/trilochan-prabakar/REMNANT/actions/workflows/tests.yml"><img src="https://github.com/trilochan-prabakar/REMNANT/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB" alt="Python 3.12+">
  <img src="https://img.shields.io/badge/Redis-7-DC382D" alt="Redis 7">
  <a href="https://github.com/trilochan-prabakar/REMNANT/releases/tag/v4.0.0"><img src="https://img.shields.io/badge/V4-v4.0.0%20released-brightgreen" alt="REMNANT V4.0.0 released"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"></a>
</p>

REMNANT is a Python security-testing framework for one focused question: **after a user's access is revoked, can the normal cache path still return a protected response that the origin now denies?**

It runs a controlled grant → cache → revoke → replay experiment against a sample protected origin and Redis. A finding is confirmed only when the origin returns HTTP 403, the normal cache path reports a hit, and the cached response contains the expected resource canary.

V2 builds on the original experiment with explicit cache-state observations, versioned metadata, differential response diagnostics, a separately selectable tenant-aware policy path, transactional SQLite evidence, and JSON/standalone HTML reports. It preserves the original three-condition finding oracle and legacy result/report compatibility.

## V3 capabilities

V3 is integrated into `main`. It adds controlled HTTP scenario execution, HTTP cache directive and freshness analysis, a separate cross-identity isolation oracle, body-free V3 SQLite evidence with run-to-run comparison, and an isolated Varnish 7.6 integration fixture for authorization replay, resource updates, cross-identity isolation, and cache invalidation. V3 is additive: V1/V2 implementation files and report contracts remain unchanged. See [V3 architecture](docs/v3-architecture.md), [V3 usage](docs/v3-usage.md), and [V3 scope](docs/v3-scope.md). The Varnish fixture is intentionally vulnerable and must only be run locally.

> **Important scope boundary:** REMNANT is a controlled research and testing harness—not a general-purpose vulnerability scanner or production authorization system. It tests only the principal, resource, origin, cache path, and conditions exercised in a run. A negative result does not prove that a target is free of cache-related authorization flaws.

## V4.0.0 — PRISM-Cache (released)

**Research title:** *Automated Phase-Aware Testing of Principal Isolation in HTTP Request Coalescing*

[![REMNANT V4.0.0](https://img.shields.io/badge/Release-v4.0.0-brightgreen)](https://github.com/trilochan-prabakar/REMNANT/releases/tag/v4.0.0)
[![V4 CI](https://img.shields.io/badge/V4%20CI-9%2F9%20passed-brightgreen)](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47879720728)

V4 introduces **PRISM-Cache**, a black-box research and testing system for evaluating principal isolation across asynchronous HTTP request-coalescing and shared-cache reuse paths. It combines response-affecting identity discovery, phase-controlled leader/follower scheduling, authentication-state modelling, per-recipient outcome evaluation, and proxy-specific adapters in one reproducible testing workflow.

### Small, defensible contribution

The contribution is the **integration of automated identity-dimension discovery with controlled coalescing-phase execution and authentication-state-aware principal-isolation verification** across different HTTP request-coalescing implementations. The contribution is scoped to this integrated methodology and its implementation; it is not a claim that the individual techniques are new, that a universal vulnerability has been found, or that the work establishes universal proxy safety.

### V4 capabilities

- **Identity discovery and differential probes:** identify response-affecting request dimensions and support pairwise isolation testing.
- **Deterministic phase control:** model request cohorts and leader/follower timing in a controlled scheduler.
- **Authentication-state modelling:** exercise controlled authorization-state transitions and evaluate recipient outcomes.
- **Explicit result oracle:** classify observations as `SAFE`, `UNSAFE`, or `INCONCLUSIVE`; insufficient evidence is not treated as proof of safety or vulnerability.
- **Evidence integrity:** record body-free transactional SQLite evidence with separate tamper-evident event and decision hash chains.
- **Proxy adapters and evaluation:** support Squid 7.8, Skipper 0.28.36/0.28.37, and Trickster 2.2.0, alongside the synthetic coalescer and diagnostic experiments.
- **Reproducibility:** provide the V4 CLI, evaluation workflows, public demo, research manuscript, documentation, and clean-checkout reproduction.

### Validation and recorded results

The final V4 GitHub Actions workflow passed all **9/9 jobs**, including clean-checkout reproduction, installed CLI validation, synthetic evaluation, real-proxy evaluation, regression tests, and dependency auditing. The Nginx and Varnish workflows also passed.

| Real-proxy target / configuration | Recorded result |
|---|---|
| Squid 7.8 | 5/5 SAFE |
| Skipper 0.28.36 | 5/5 INCONCLUSIVE |
| Skipper 0.28.37 | 5/5 SAFE |
| Trickster 2.2.0 | 5/5 SAFE |
| Skipper diagnostic v0.28.37 | 5/5 SAFE |
| Skipper loopback experiment | 5/5 INCONCLUSIVE |

The cumulative synthetic A–E evaluation validated 150/150 records. The direct-backend experiment encountered a diagnostic failure and remains recorded as a failure rather than a successful result.

### Scope and limitations

The real-proxy matrix used five trials per target and is exploratory, not exhaustive. It does not establish universal proxy safety or vulnerability, and the tested flows do not represent every internal coalescing lifecycle or real authentication-state transition. Synthetic fault results are conditional on the injected fault model. Hash chains provide tamper evidence, not external signatures or immutable storage.

Independent second-operator reproduction and independent external security and scholarly reviews remain future work. The prior-art investigation supports only the narrowly scoped integrated-methodology contribution; it is not an exhaustive literature or patent review and does not establish absolute novelty or patentability.

### V4 documentation and evidence

- [V4 research and engineering specification](docs/v4-prism-cache-spec.md)
- [V4 prior-art register and novelty caveats](docs/v4-prior-art-register.md)
- [Original 12-phase V4.0.0 release roadmap](docs/v4-phase-roadmap.md)
- [V4 usage and CLI](docs/v4-usage.md)
- [V4 public demonstration](docs/v4-public-demo.md)
- [Cumulative A–E evaluation results](docs/v4-cumulative-ablation-results.md)
- [Real-proxy research and versioned test matrix](docs/v4-proxy-research.md)
- [Final V4 research manuscript](docs/v4-research-paper.md)
- [Final technical audit](docs/v4-final-technical-audit.md)
- [Final evidence audit](docs/v4-final-evidence-audit.md)
- [Final closeout decision register](docs/v4-final-closeout-decision.md)
- [Final prior-art and claim review](docs/v4-final-research-review.md)
- [V4 GitHub Actions — all nine jobs passed](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47879720728)
- [Nginx validation workflow](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47879720861)
- [Varnish validation workflow](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47879720687)
- [Published V4.0.0 release](https://github.com/trilochan-prabakar/REMNANT/releases/tag/v4.0.0)

## V4 research continuation — PR #20

The released **V4.0.0** implementation is the stable baseline. A separate, additive V4 research continuation is documented under [V4 Research](v4-research/README.md) and tracked in [PR #20](https://github.com/trilochan-prabakar/REMNANT/pull/20). This continuation does not redefine the released V4.0.0 scope or alter the historical 12-phase release roadmap.

The research continuation uses a Go controlled origin, Rust experiment runner and Python recipient-level oracle. Its proxy investigations cover pinned NGINX, Squid, Trickster, Varnish and Apache Traffic Server configurations. Experimental phases are documented individually, with invalid, incomplete, timeout and unsupported outcomes retained rather than promoted to passes.

### Research closeout status

- Phases 1–20 are indexed experimental phases; Phase 20's audited campaign contains 180 valid trials and 540 valid recipient rows across six frozen cells.
- Phase 19 directly observes Trickster Progressive PCF `AddClient` registration at the instrumented call site. Registration does not prove complete stream delivery.
- Phase 21 is the final evidence and claim audit; Phase 22 is repository-side closeout, not a new proxy experiment.
- The Phase 22 closeout audit passed on commit `cd103800fde775155acfa8f3436ca0f9ccb5b9c4`. Its checks cover the evidence index, ten bounded claims, manuscript/research naming and internal links.
- The manuscript remains an internal-review draft. It has not been submitted, accepted or externally reviewed; independent reproduction and external review remain outstanding.

**PR boundary:** PR #19 is the base audit/cleanup branch and PR #20 is the additive V4 research continuation stacked on it. Both PRs must remain open, draft and unmerged. No merge, new release or publication authorization is implied by passing CI. No Phase 23 is planned.

See the [V4 Research closeout record](v4-research/research/phase-22/phase-22-final-closeout-2026-12-26.md) and [Phase 22 workflow](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51892252229).

## Why this matters

Imagine an employee opens a confidential report and a reverse proxy or application cache stores the successful response. Later, their role is downgraded or access is revoked. The origin now returns HTTP 403, but a cache path that does not re-check authorization may continue serving the old response until expiry. This is a confidentiality issue, not merely a stale-page issue. The closest broad weakness association is [MITRE CWE-524](https://cwe.mitre.org/data/definitions/524.html), which concerns sensitive information in a cache being accessible outside its intended control sphere. This is a conceptual association, not an automatic CWE mapping for every replay. [CWE-613](https://cwe.mitre.org/data/definitions/613.html) is deprecated by MITRE and is not used as a V2 mapping.

## Demo preview

The following is an illustrative preview of the standalone HTML report generated by REMNANT. It shows the report layout and three-condition finding summary; it is not a captured run or external-target evidence.

<p align="center"><img src="docs/images/report-preview.svg" alt="Illustrative REMNANT HTML report preview" width="100%"></p>

Generate a real report with the Docker quickstart below.

## At a glance

- **Authorization replay:** grant access, prime Redis, revoke access, query the origin directly, then query through the cache.
- **Strict finding criteria:** a cache hit alone is never treated as a finding.
- **Cache diagnostics:** distinguish `HIT`, `MISS`, `EXPIRED`, `UNKNOWN`, `BACKEND_ERROR`, and `INVALID_METADATA`.
- **Response analysis:** compare HTTP status, selected headers, body digest, and resource canary.
- **Tenant-aware path:** exercise a separately selectable default-deny policy engine with tenant boundaries.
- **Evidence:** persist body-free analysis alongside the six legacy evidence stages in SQLite; generate JSON and standalone HTML reports.
- **Robustness tests:** cover real loopback HTTP, Redis integration, transient backend failures, recovery, and bounded concurrent runs.

## The finding oracle

A result is `CONFIRMED` only when **all three** conditions are true:

| Condition | Required observation |
|---|---|
| Origin denies | Cache-bypassed origin returns HTTP `403` after revocation |
| Cache hit | Normal cache path returns `HIT` |
| Expected resource returned | Cached response contains the expected resource canary |

```text
Origin HTTP 403
      AND
Cache path HIT
      AND
Expected resource canary matches
      =
   CONFIRMED
```

Differential response analysis is diagnostic evidence. It does not override or replace this three-condition oracle.

## Architecture

The diagram below describes the V1/V2 Redis-backed experiment path, not the separate V3 HTTP scenario runner. See [V3 architecture](docs/v3-architecture.md) for V3's components, request flow, evidence model, and integration boundaries. The V2 tenant-aware policy is an explicitly selectable path; the legacy V1-compatible policy remains available.

```mermaid
flowchart LR
    U[Experiment inputs] --> E[Experiment engine]
    E --> P[Authorization policy]
    E --> O[Protected origin adapter]
    E --> C[Redis cache manager]
    O --> E
    C --> E
    E --> A[Three-condition finding oracle]
    E --> D[Differential response analysis]
    A --> S[SQLite evidence store]
    D --> S
    S --> R[JSON and HTML reports]
```

### Interpreting a confirmed result

A confirmed result means the experiment observed all three required facts in the same run:

```text
origin_status       = 403
cache_observation   = HIT
canary_match        = true
finding_status      = CONFIRMED
```

If any condition is absent—for example, the cache misses, the origin does not deny access, or the canary does not match—the strict oracle does not confirm a finding. Cache diagnostics and differential comparisons remain useful evidence, but they are not substitutes for the oracle.

## Experiment flow

```mermaid
sequenceDiagram
    autonumber
    participant E as REMNANT experiment
    participant P as Authorization policy
    participant O as Protected origin
    participant C as Redis cache
    E->>P: Grant principal access
    E->>O: Request protected resource
    O-->>E: HTTP 200 + canary
    E->>C: Normal cache request / prime
    C-->>E: MISS, then store response
    E->>P: Revoke principal access
    E->>O: Bypass cache and request again
    O-->>E: HTTP 403
    E->>C: Normal cache request
    C-->>E: HIT + cached response
    E->>E: Evaluate three-condition oracle
    E->>E: Persist evidence and generate reports
```

The default origin adapter uses an in-process FastAPI application through HTTPX ASGI transport. A loopback-only HTTP adapter is available for controlled network-boundary integration tests. Redis is a separate service.

## Architecture and design notes

| Component | Responsibility |
|---|---|
| Authorization | V1-compatible grant/revoke policy and separately selectable V2 tenant-aware PolicyEngine |
| Origin adapters | Protocol boundary, in-process ASGI adapter, and bounded loopback HTTP adapter |
| Cache manager | Redis response snapshots, TTL handling, cache observations, and metadata validation |
| Analysis | Differential comparison of selected response dimensions |
| Finding oracle | Exact three-condition decision; diagnostic analysis cannot independently confirm |
| Evidence store | Versioned, transactional SQLite persistence |
| Reporting | JSON schema 2.0 and standalone HTML; legacy schema 1.0 remains supported |

Further reading:
- [V1/V2 architecture and experiment sequence](docs/architecture.md)
- [V3 HTTP scenario architecture](docs/v3-architecture.md)
- [V3 usage and scenario format](docs/v3-usage.md)
- [V3 scope and implementation status](docs/v3-scope.md)
- [V2 tenant-aware experiment path](docs/v2-tenant-aware-experiment.md)
- [Security scope, assumptions, and limitations](docs/security-and-limitations.md)
- [V2 phase completion records](docs/v2-phase-1.md), [Phase 2](docs/v2-phase-2.md), [Phase 2.1](docs/v2-phase-2.1.md), [Phase 3](docs/v2-phase-3.md), [Phase 4](docs/v2-phase-4.md)

## Technology

- Python 3.12+
- FastAPI and HTTPX
- Redis 7
- SQLite (`sqlite3`)
- pytest
- Docker Compose for the local Redis service

## Requirements

- Python 3.12 or newer
- Docker Engine with Docker Compose, or another Redis 7 service reachable at `localhost:6379`
- Git

## One-command Docker quickstart

With Docker Engine and the Compose plugin installed, run from the repository root:

```bash
docker compose up --build
```

Compose starts Redis 7, runs the REMNANT demo, and launches an isolated Nginx `proxy_cache` target with a small protected FastAPI origin. The REMNANT demo uses its in-process origin and writes JSON and standalone HTML reports to `reports/generated/` on the host. The Nginx check independently demonstrates a real proxy cache returning a cached 200 after its origin has begun returning 403. Both one-shot check containers exit after completion; the supporting services remain available until stopped.

```bash
docker compose down
```

Use `docker compose down -v` only if you also want to delete the named Redis data volume.

The Nginx target and its exact test sequence are documented in [the Nginx integration lab](examples/nginx-cache/README.md). It is an intentionally vulnerable fixture for local testing, not a production configuration.

## Installation (Ubuntu / WSL2)

Install the Python environment tools if needed:

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3-pip
```

Clone and install the project:

```bash
git clone https://github.com/trilochan-prabakar/REMNANT.git
cd REMNANT
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

Start Redis from the repository root:

```bash
docker compose up -d redis
docker compose ps
```

The Compose configuration publishes Redis on `localhost:6379` and uses the named volume `remnant_redis_data`. Integration tests use `redis://localhost:6379/0`, skip when Redis is unavailable, and use unique key prefixes rather than flushing the database.

## Run the tests

```bash
python -m pytest -q
```

The full test suite includes unit tests and tests that exercise a real local Redis service. The GitHub Actions workflow runs Python 3.12 with Redis 7.

## Run a complete experiment

With the virtual environment active and Redis running:

```bash
python - <<'PY'
import json
from uuid import uuid4

from redis import Redis

from remnant.cache.manager import RedisCacheManager
from remnant.engine.experiment import CacheReplayExperiment
from remnant.reporting import ReportGenerator
from remnant.storage import SQLiteEvidenceStore

redis = Redis.from_url(
    "redis://localhost:6379/0",
    socket_connect_timeout=2,
    socket_timeout=2,
)
redis.ping()

cache = RedisCacheManager(
    client=redis,
    key_prefix=f"remnant:demo:{uuid4().hex}:",
)
result = CacheReplayExperiment(cache=cache).run(
    "alice",
    "document-1",
    ttl_seconds=60,
)

if result.finding_status != "CONFIRMED":
    raise SystemExit(f"Expected a confirmed demo result: {result}")

store = SQLiteEvidenceStore("reports/evidence.sqlite3")
store.save_experiment(result)
saved = store.get_experiment(result.experiment_id)
assert saved is not None and len(saved["evidence"]) == 6

generator = ReportGenerator(store, "reports/generated")
json_path = generator.generate_json(result.experiment_id)
html_path = generator.generate_html(result.experiment_id)

report = json.loads(json_path.read_text(encoding="utf-8"))
assert report["finding_status"] == "CONFIRMED"
assert report["oracle"]["finding_confirmed"] is True
assert html_path.is_file()
assert "CONFIRMED" in html_path.read_text(encoding="utf-8")

print(f"Experiment: {result.experiment_id}")
print(f"Finding: {result.finding_status}")
print(f"Evidence stages reloaded: {len(saved['evidence'])}")
print(f"JSON report: {json_path}")
print(f"HTML report: {html_path}")
redis.close()
PY
```

Expected observations in the included demonstration:

| Stage | Expected result |
|---|---|
| Initial authorized origin request | HTTP 200 |
| Cache prime | MISS, response stored |
| Permission revocation | Successful |
| Cache-bypassed origin request | HTTP 403 |
| Normal cache request | HIT |
| Canary comparison | Match |
| Finding | **CONFIRMED** |

The generated experiment ID links the result, SQLite record, and both reports. Runtime output is written under `reports/`, which is ignored by Git except for its tracked placeholder.

### Example confirmed outcome

The demonstration should end with the following key result fields (the experiment ID and report paths vary by run):

```text
Finding: CONFIRMED
Evidence stages reloaded: 6
JSON report: reports/generated/<experiment-id>.json
HTML report: reports/generated/<experiment-id>.html
```

This is an output-shape example, not a captured terminal recording. The executable demo above is the source of truth for reproducing it.

## Project layout

```text
.
├── docs/                 # V1/V2 and V3 architecture, security notes, phase records
├── src/remnant/
│   ├── analysis/         # Differential analysis and finding oracle
│   ├── api/              # Protected origin applications
│   ├── auth/             # V1 policy and V2 authorization foundation
│   ├── cache/            # Redis cache manager and metadata
│   ├── engine/           # Experiment orchestration
│   ├── origin/            # Origin adapter implementations
│   ├── reporting/        # JSON and standalone HTML reports
│   ├── storage/          # V1/V2 SQLite evidence persistence
│   └── v3/               # V3 HTTP analysis, scenario runner, isolation oracle, evidence
├── tests/                # Unit, integration, recovery, and concurrency tests
├── docker-compose.yml
└── pyproject.toml
```

V4.0.0 includes the separate `remnant-v4` console command documented in [V4 usage](docs/v4-usage.md). V1/V2/V3 interfaces and their documented compatibility boundaries remain preserved.

## Threat model

**Protected asset:** a response containing data that should no longer be available to a principal after access is revoked.

**Security question:** does the normal cache path return a previously authorized representation after an independent, cache-bypassed origin request denies the same principal?

**Adversary / failure model:** a caller whose authorization has been revoked or whose role/tenant membership has changed can still reach the ordinary application request path. The experiment is designed to expose stale cache authorization decisions and isolation mistakes that cause a response to be reused outside its intended principal/resource context.

**Trust boundaries:** the protected origin is authoritative for the current authorization decision; Redis stores a previously authorized response; the harness observes both paths independently and evaluates them. Redis is trusted for this experiment. The response body and SHA-256 metadata are not independently authenticated.

**Cache-key dimensions exercised by the harness:** experiment ID, principal ID, and resource ID; the separately selectable V2 policy-engine path also includes the tenant ID resolved from its in-memory identity registry. These dimensions isolate REMNANT's own entries. They do not prove that an external application uses safe cache keys, and V2 does not test omitted-identity cache keys in Nginx, Varnish, a CDN, or a framework cache.

**Real-component validation:** the V2 suite exercises a real Redis 7 service and a loopback-only HTTP origin adapter. These validate the backend and network transport boundary; they are not a reverse-proxy/CDN cache assessment.

## Security assumptions and limitations

- The default authorization policy and sample resource catalogue are in-memory fixtures; policy state does not survive process restarts.
- The default origin is an in-process ASGI application. The loopback adapter is restricted to literal loopback addresses and explicit ports; REMNANT does not automatically scan arbitrary remote services.
- The included origin uses fixed sample resources and treats the supplied principal identifier as test input, not authenticated identity.
- The V2 PolicyEngine path uses in-memory identity, tenant, resource, and permission registries. It is not a production identity provider.
- The SHA-256 body digest detects inconsistency between a response and its accompanying digest. Because both are stored together, it is not an authenticity guarantee against an actor who can rewrite the Redis payload.
- Concurrency tests verify bounded run isolation and atomic replacement of one serialized Redis value. They do not claim distributed linearizability or thread-safety for shared mutable policy objects.
- A `NOT_FOUND` result means the three finding conditions were not all observed in that run. It does not prove that the target system is free of cache-related authorization flaws.
- The harness does not model every cache product, CDN, proxy, browser cache, invalidation policy, HTTP caching directive, or production deployment topology.

Read [Security and limitations](docs/security-and-limitations.md) before interpreting results. Use REMNANT only against systems and data you are authorized to test; the included demonstration targets its own sample origin.

## Project status

**Latest published release: [REMNANT v4.0.0 — PRISM-Cache](https://github.com/trilochan-prabakar/REMNANT/releases/tag/v4.0.0).** V4 is merged into `main`, tagged as `v4.0.0`, and publicly released on 7 December 2026. The tag resolves to the release commit. The final V4 CI workflow passed all nine jobs; Nginx and Varnish validation workflows also passed.

V1, V2 and V3 remain preserved. V4 closes the agreed implementation and release scope while explicitly documenting the limits of the exploratory real-proxy matrix and the independent reviews/reproduction that remain future work. Further work beyond the released REMNANT V4 scope is intentionally not pre-scoped; it should follow additional research and evaluation rather than an arbitrary feature checklist.

### REMNANT V4 research continuation

The REMNANT V4 research continuation has completed Phases 1–20 and passed the Phase 21 evidence and claim audit. Its implementation and evidence are organized across the Go controlled origin, Rust runner, Python recipient oracle and selected proxy adapters. The bounded experiments cover NGINX, Squid, Trickster, Varnish and Apache Traffic Server, with explicit configuration and phase limitations.

- **Phase 5:** Initial proxy adapters; 75 audited reports and 3,775 valid recipient rows.
- **Phase 6:** Varnish 9.1.0 and Apache Traffic Server 10.2.1 integrations, T0 confirmatory controls and ATS open-read-retry controls.
- **Phase 7:** Eight valid cross-proxy E10 pilot cells (40 trials/120 recipient rows) and a four-cell, 100-trial-per-cell Varnish T1 baseline/tenant-key comparison. The original Varnish T2 issue remains intermittent and unresolved.
- **Phase 8:** Five-repetition synthetic NGINX trusted-identity pilot and invalid-credential warm-cache control.
- **Phase 9:** Frozen 30-repetition I01–I06 NGINX trusted-identity confirmatory campaign. I01–I04 met their expected recipient outcomes; I05 rejected all 30 invalid replays after warm-up with zero protected-origin requests; I06 reproduced 30/30 wrong-representation outcomes in the isolated claim-keyed negative control. The raw artifact was downloaded and independently audited.

The consolidated research package is available in the [V4 research README](v4-research/README.md), with the [Phase 10 manuscript](v4-research/research/phase-10/remnant-v4-research-manuscript-2026-12-21.md), [Phase 21 evidence and claim audit](v4-research/README.md#phase-21--final-evidence-and-claim-audit), and [Phase 22 final closeout](v4-research/research/phase-22/phase-22-final-closeout-2026-12-26.md).

These are synthetic, configuration-specific findings. Client-visible response correlation does not prove internal follower attachment; direct Trickster PCF registration evidence applies only to the instrumented AddClient call site and does not prove complete stream delivery. The full E01–E10 × proxy × phase matrix is not complete, and Varnish T2 remains unresolved.

**Publication status:** the manuscript remains an internal-review draft; it has not been submitted, accepted or externally reviewed. Independent second-operator reproduction and external technical review remain outstanding.

The research continuation is tracked separately from the released V4.0.0 baseline on [open draft PR #20](https://github.com/trilochan-prabakar/REMNANT/pull/20), which remains unmerged. See [CHANGELOG.md](CHANGELOG.md) for release history.
