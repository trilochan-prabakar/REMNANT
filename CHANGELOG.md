# Changelog

Notable changes to REMNANT are documented here.

## 4.0.0 — REMNANT V4 / PRISM-Cache

REMNANT V4 adds a controlled research harness for evaluating principal isolation during HTTP request coalescing. It is additive to the published V1/V2/V3 functionality.

### Added

- Controlled synthetic origin and event model with per-principal response canaries.
- Separate credential-validity and authentication-result state, including a controlled post-follower/pre-origin-authorization transition.
- Deterministic leader/follower scheduling and resource-only versus principal/resource synthetic coalescing modes.
- Per-recipient SAFE / UNSAFE / INCONCLUSIVE decisions using response identity, body-canary and principal-specific-header evidence.
- Transactional SQLite experiment evidence with separate event and decision hash chains, verification, listing and body-free export.
- Differential response-affecting identity discovery and pairwise interaction experiments.
- Controlled response-policy inputs for Cache-Control, Vary, Set-Cookie and ETag/conditional requests.
- Pinned real-proxy integration matrix for Squid 7.8, Skipper v0.28.36/v0.28.37 and Trickster 2.2.0.
- Cumulative A–E synthetic evaluation, labeled reference-dataset evaluation and clean-checkout reproduction script.
- `remnant-v4` CLI and reproducible safe-versus-unsafe public demonstration.

### Final hardening and closeout

- SQLite evidence paths expand `~`, reject database-path symlinks, and use POSIX mode `0600`; CLI evidence exports reject symlinks and use POSIX mode `0600`.
- Malformed YAML errors report safe line/column information without echoing source content; CLI filesystem and SQLite errors are returned as concise errors rather than tracebacks.
- Scheduler timeout inputs reject NaN and infinite values; repeated barrier aborts preserve the first abort reason.
- `constraints-v4.txt` records the tested dependency snapshot and is used by V4 CI/reproduction; `pip-audit` reported no known vulnerabilities in that snapshot.

### Validation and evidence

- Full V1/V2/V3/V4 regression and Python 3.12 / Redis 7 CI; post-merge V4 run `47876712712` passed all nine jobs on `main`, including the real-proxy matrix. Nginx run `47876713270` and Varnish run `47876712876` also passed.
- 150/150 valid synthetic A–E trials (30 per condition); E's 30/30 UNSAFE result is conditional on the injected synthetic fault and is not general detection accuracy.
- Five-trial-per-target real-proxy matrix; Skipper v0.28.36 black-box outcomes remain INCONCLUSIVE, while tested Squid 7.8, Skipper v0.28.37 and Trickster 2.2.0 trials were SAFE under the recorded conditions.
- Separate upstream Skipper regression reproduces the known defect on v0.28.36 and passes on v0.28.37.
- Maintainer-operated Ubuntu WSL2 reproduction: 523 tests passed and 150/150 cumulative A–E records were valid.

### Compatibility and scope

- V4 is additive under `src/remnant/v4/`; V1/V2/V3 source modules, schemas, report contracts and existing workflows remain preserved.
- PRISM-Cache is a controlled research/testing harness, not a production proxy or unrestricted scanner.
- No universal novelty, proxy coverage, or detection-accuracy claim is made.
- See [V4 public demonstration](docs/v4-public-demo.md), [V4 usage](docs/v4-usage.md), [V4 research manuscript](docs/v4-research-paper.md), and [V4 release checklist](docs/v4-release-and-publication.md).


## 3.0.0 — REMNANT V3

V3 extends the controlled authorization-replay experiment into a repeatable HTTP cache testing harness. It is additive to the V1/V2 implementation.

### Added

- HTTP cache directive, freshness, Vary, Set-Cookie, and observed cache-state analysis.
- Validated YAML scenarios and a bounded asynchronous origin/proxy request runner.
- Separate four-condition cross-identity isolation oracle.
- Explicit fixture lifecycle controls for grant, revoke, resource update, and proxy PURGE.
- V3-specific transactional SQLite evidence and run-to-run comparison.
- Optional persistence of identity-isolation decisions linked to a V3 run.
- Real Varnish 7.6 integration for stale authorization replay, cross-identity cache-key collision, resource update staleness, and PURGE invalidation.
- Read-only scenario batches support bounded concurrency; state-changing lifecycle scenarios are rejected by batch execution to prevent shared-fixture interleaving.
- GitHub Actions validation for the full regression suite, V3 compilation, and real Varnish integration on pull requests and pushes to `main`.

### Compatibility and scope

- V1 and V2 source modules, result/report contracts, and evidence schemas remain unchanged.
- V2 remains frozen.
- V3 protocol diagnostics are not vulnerability findings by themselves; strict finding oracles remain separate.
- REMNANT remains a controlled testing harness, not an unrestricted internet scanner.

### Validation

- The V3 pull request completed all five checks successfully before merge.
- The post-merge `main` workflow completed successfully.
- See [V3 scope](docs/v3-scope.md) and [V3 architecture](docs/v3-architecture.md) for validation boundaries and limitations.

## 2.0.0 — REMNANT V2

REMNANT V2 expands the original controlled cache-replay experiment while preserving its V1-compatible finding oracle and legacy result/report fields.

### Added

- Explicit cache observation states: HIT, MISS, EXPIRED, UNKNOWN, BACKEND_ERROR, and INVALID_METADATA.
- Schema-versioned cache metadata with principal, resource, optional tenant, response status, timestamps, and a SHA-256 response-body consistency digest.
- Differential response analysis for HTTP status, selected headers, body digest, and expected canary.
- Origin adapter protocol with in-process ASGI and loopback-only HTTP implementations.
- Transactional, versioned SQLite persistence for body-free analysis evidence alongside the six legacy evidence stages.
- JSON report schema 2.0 and standalone HTML analysis reporting, while retaining legacy schema 1.0 report support.
- A separately selectable tenant-aware PolicyEngine experiment path with registry-derived tenant context, tenant-scoped authorization, and tenant-aware cache metadata.
- Integration coverage for real Redis and loopback HTTP, transient Redis failure and recovery, and bounded concurrent experiment isolation.

### Compatibility

- The original V1-compatible AuthorizationPolicy path remains the default.
- The exact three-condition finding oracle remains unchanged: origin HTTP 403, cache HIT, and expected resource canary match.
- Differential analysis is diagnostic evidence only and cannot independently confirm a finding.
- Legacy result fields, six-stage evidence, and schema 1.0 report support are retained.

### Security and scope notes

- The SHA-256 digest is a consistency check, not an authenticity guarantee; response and digest are stored together in Redis.
- Tenant-aware authorization uses in-memory registries and is a controlled fixture, not a production identity provider.
- REMNANT is a controlled testing harness, not an arbitrary website scanner or production security product.
- See [Security and limitations](docs/security-and-limitations.md) for assumptions, trust boundaries, and interpretation guidance.

### Validation record

- GitHub Actions: 215 tests passed on the V2 development branch (Python 3.12 / Redis 7).
- Local WSL: 215 tests passed, as reported by the project maintainer.
