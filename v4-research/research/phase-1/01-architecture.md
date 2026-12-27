# REMNANT V4 Research — Technical Architecture

**Status:** Frozen design baseline; implementation pending.

## Objectives
Control origin response timing; schedule concurrent requests at observable boundaries; distinguish intended cohort membership from proven internal attachment; compare proxy mechanisms fairly; evaluate recipients independently; preserve replayable evidence.

## Language boundaries
| Language | Component | Responsibility |
|---|---|---|
| Go | Controlled origin | HTTP simulator, header/body gates, chunk streaming, origin IDs/events |
| Rust | Orchestrator | Concurrent clients, phase scheduler, synchronization, streaming capture, deadlines, replay |
| Python | Analysis | Deterministic eligibility oracle, statistics, proxy comparison, reports |

Go uses `net/http`; Rust uses Tokio and Hyper; Python uses typed models and may use pandas/SciPy. AI/ML may propose scenarios or cluster failures but never decides correctness.

## Communication and evidence
- Scenario definitions: YAML.
- Canonical event stream: JSONL.
- Per-recipient result: JSON.
- Local control interface: HTTP/JSON.
- Initial schema version: `1.0.0`.
- Canonical evidence: raw JSONL, scenario/config snapshots and SHA-256 manifest.
- SQLite/report databases are derived indexes, never the only evidence copy.

Events include schema version, event/experiment/trial/scenario IDs, component/type, sequence, UTC and monotonic timestamps, clock domain, evidence grade/source and event payload. Never persist raw Authorization, Cookie, password, token, API key or real user data. Use synthetic labels and credential-profile IDs.

## Timing model
- **T0:** leader reaches controlled origin; response headers held; followers launched.
- **T1:** leader headers observed by runner at client; origin body held; followers launched.
- **T2:** leader receives first body chunk; later chunks held; followers launched.

These are runner-observable schedules, not proof of internal proxy attachment. The Go origin exposes a data plane and private control plane for health, gate state and explicit release. Rust waits for explicit events; sleeps are not synchronization primitives. Timeouts are safety bounds, not phase transitions. If a proxy buffers until completion, mark T1/T2 unsupported for that configuration.

## Two eligibility stages
**Admission eligibility:** whether a request may wait on or join a pending operation.  
**Response-reuse eligibility:** whether the completed response may be used for that recipient after response metadata and representation dimensions are known.

A follower can be admitted before cacheability is known and later be forwarded independently. Never collapse these stages into one Boolean.

## Proxy adapters
Each adapter is version/configuration-specific and declares mechanism, supported phases, streaming capability, delivery mode, attachment evidence, native observations, reuse decision point, timeout behaviour and unsupported observations.

Mandatory initial targets:
1. NGINX — `proxy_cache_lock` / single cache-element population.
2. Squid — collapsed forwarding.
3. Trickster — basic and progressive collapsed forwarding.

Extended targets:
4. Apache Traffic Server — read-while-writer.
5. Varnish — busy objects/waiting lists.

Three deep integrations are the release floor; five are the expanded target. NGINX waiters can escape on lock timeout/age; Squid's documented collapse window ends when response headers are parsed; Varnish depends on cacheability/VCL; ATS is configuration-dependent; Trickster late-follower behaviour requires pinned-version validation. These mechanisms are not interchangeable.

## V4 boundary
Use existing V4 scheduler/barrier, event, adapter, oracle and evidence designs as references. Port required semantics into V4 research-specific components. Do not modify or depend on changes to `src/remnant/v4/`, V4 tests, schemas, workflows or release artifacts.

## Repository layout
```
v4-research/
  origin-go/ runner-rust/ analysis-python/
  experiment/{scenarios,schemas,corpus}/
  adapters/{nginx,squid,varnish,traffic-server,trickster}/
  fault-injection/ observability/ dashboard/ regression/ benchmarks/
  research/{methodology,related-work,results,paper}/
  tests/ scripts/ compose/ artifacts/
```
Keep root V4 Compose, package, CLI and CI files unchanged; the research harness has separate configuration.

## Tooling and AI
Use Go net/http, Tokio/Hyper, Python pandas/SciPy and selective OpenTelemetry for our components. Toxiproxy, Vegeta, mitmproxy, Grafana/Jaeger, Loom/Shuttle and fuzzing are optional; adopt only after license, maintenance, resource cost and value review. Load generators do not replace the phase scheduler.

AI may suggest scenarios and cluster failures. It must not decide correctness, invent events, silently alter frozen scenarios or convert inconclusive evidence into a finding. Human-review and version AI-generated scenarios; record model/version, prompt, output, review and corpus hash.

## Safety
Use synthetic identities/data; bind controls to loopback/private Docker networks; never expose gate release publicly; bound concurrency, body sizes and timeouts; no production/customer traffic in initial matrix.
