# REMNANT V4 / PRISM-Cache — Internal Technical Audit

**Audit date:** 7 December 2026  
**Audited revision:** merge commit `984d11081438f0b182f1047046e62b100ce60584`  
**Audit branch:** `v4-final-audit`  
**Review type:** Maintainer-assisted internal review. This is not an independent code audit or security certification.

## Executive status

The merged V4 implementation is additive under `src/remnant/v4/`, with dedicated V4 tests under `tests/v4/`; legacy V1/V2/V3 modules and regression tests remain present. The original main-branch V4 trigger gap was corrected in PR #16. The post-merge V4 workflow `47876712712` passed all nine jobs on `main`, including the real-proxy matrix; Nginx and Varnish post-merge workflows also passed.

**Release recommendation: GO for V4.0.0 publication after creating and verifying the tag and GitHub release. External independent reviews remain deferred and explicitly disclosed.**

## Confirmed findings

### TECH-01 — V4 workflow did not run on pushes to main
- **Severity:** Medium (release-process / regression assurance)
- **Evidence:** At the audited merge commit, `.github/workflows/v4-tests.yml` triggered pushes only to `remnant-v4-development` and pull requests targeting `main`. The post-merge push run list for merge SHA `984d1108...` contained the legacy Tests and V3 workflows, but no V4 workflow.
- **Impact:** Passing PR checks validates the PR head, but there was no automatic full V4 regression, package smoke, cumulative evaluation, public demo, and real-proxy matrix run on the exact merged `main` commit.
- **Required fix:** Include `main` in the V4 workflow push branches and verify the resulting main-branch run.
- **Status:** Corrected and validated on `main`; V4 workflow run `47876712712` passed all nine jobs.

### TECH-02 — Publication status is stale in canonical documentation
- **Severity:** Medium (publication correctness)
- **Evidence:** At the audited merge SHA, `docs/v4-phase-roadmap.md` and `docs/v4-release-and-publication.md` still state PR #15 is open/draft/unmerged or that merge is pending. The README still calls V4 a release candidate. GitHub confirms PR #15 is merged and the merge commit is `984d11081438f0b182f1047046e62b100ce60584`.
- **Impact:** Readers receive contradictory repository status and cannot reliably determine what remains before publication.
- **Required fix:** Update README, roadmap, release checklist and provenance references after final CI results. Distinguish merged source, release candidate, tag, and published release.
- **Status:** Corrected in PR #16 and the final post-merge documentation update. The public release tag and GitHub release remain pending.

### TECH-03 — SQLite database path does not consistently expand a leading home-directory marker
- **Severity:** Low (usability / portability)
- **Evidence:** The merged `V4EvidenceStore.__init__` expanded `~` for parent creation but passed the original unexpanded string to `sqlite3.connect`.
- **Impact:** A caller passing a path such as `~/remnant/evidence.sqlite3` may create the parent under the home directory but ask SQLite to open a literal path containing `~`, causing a failure or an unexpected relative path.
- **Fix:** Normalize the non-memory database path once with `Path(...).expanduser()` and use the normalized value for both directory creation and SQLite connection; add a regression test.
- **Status:** Path normalization, symlink rejection, POSIX mode enforcement and regression tests passed in post-merge V4 run `47876712712`.

### TECH-04 — Dependency versions were not fully constrained in the merged source
- **Severity:** Medium (reproducibility / supply-chain hygiene)
- **Evidence:** `pyproject.toml` declares unbounded `fastapi`, `httpx`, and `redis`, and only a lower bound for `PyYAML`. Development dependencies are also broadly unbounded. The workflow installs from the live package index without a lock or constraints file.
- **Impact:** A future clean install can resolve materially different dependency versions from those used in the recorded experiments, weakening reproducibility and increasing exposure to upstream breaking or vulnerable releases.
- **Required fix:** Record tested dependency versions in a constraints/lock file and use it in reproduction/CI, or define supported version ranges and document the resolver policy. Do not invent pins without rerunning the full suite.
- **Status:** `constraints-v4.txt` is used by V4 CI/package installation. Post-merge V4 run `47876712712` passed the full suite and `pip-audit` reported no known vulnerabilities. This is a tested-environment snapshot, not continuous vulnerability monitoring.

## Areas reviewed and observations

### Architecture and module boundaries
- V4 is organized into adapters, authentication, CLI, core, evidence, identity, oracle, origin, reporting and scheduler modules.
- V4 has dedicated tests for adapter contracts, authentication/coalescing, barriers, configuration, event journal, evidence store, experiment runner, identity discovery/interactions, origin policy, oracle, reporting and proxy integration.
- The V4 namespace is additive; V1/V2/V3 source and test trees remain in the merged tree.
- No architectural defect is confirmed from the reviewed material. A complete dependency-direction/cycle audit remains outstanding.

### Configuration
- The YAML loader uses `yaml.SafeLoader`, rejects duplicate mapping keys, rejects unknown/missing keys, restricts schema version, bounds timeout and principal/resource counts, validates synthetic labels, and does not accept arbitrary target URLs or executable configuration.
- No configuration-validation defect is confirmed in the reviewed loader.

### Authentication and principal isolation
- Credential validity and authentication-result state are separate enums and are protected by an `RLock`.
- Revoked and expired credentials are denied regardless of cached successful authentication-result state.
- Transition tables restrict invalid state transitions.
- The synthetic runner has distinct phased/concurrent schedules and coordinates transitions around barriers.
- The reviewed tests include follower cancellation and leader cancellation behavior.
- These findings support the documented synthetic harness behavior only; they do not establish real-proxy authentication-state transition coverage.

### Oracle and evidence
- The recipient oracle checks foreign canary/header evidence before classifying by HTTP status.
- Missing or unrecognized evidence remains INCONCLUSIVE rather than being silently classified SAFE.
- SQLite writes run/event/decision rows in a transaction and roll back on exceptions.
- Event and recipient-decision records use separate hash chains; verification checks sequence continuity, row counts, previous hashes and stored chain heads.
- These chains are tamper-evident within the database model, not externally signed or independently anchored.

### Experimental interpretation
- A–D are evidence-availability conditions, not accuracy comparisons.
- E's 30/30 result is conditional on one controlled synthetic fault and one shared execution environment.
- The two-record reference evaluation is a loader/metrics smoke check, not a performance sample.
- Real-proxy results are five trials per target and exploratory.
- The official Skipper v0.28.36 black-box results remain INCONCLUSIVE; the separate upstream regression test is distinct evidence.
- Real-proxy authentication transitions, internal follower lifecycle phases and Trickster progressive streaming are not demonstrated.

## Final validation evidence

- PR #16 merged to `main` as `c6d8e83c9290d593a379963f6560e75f550891f2`.
- Post-merge V4 workflow [47876712712](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47876712712): all nine jobs passed, including the real-proxy matrix and `pip-audit`.
- Nginx proxy_cache workflow [47876713270](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47876713270) passed.
- Varnish 7.6 integration workflow [47876712876](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47876712876) passed.
- Main-branch real-proxy artifact ID `16084534982`; ZIP SHA-256 `246b97ea48fcc2dcedbd4c39e07f7c6c9a7c150db61062848709b2e5bcb36bee`.

## Earlier candidate validation evidence

- PR #15 merged at `984d11081438f0b182f1047046e62b100ce60584`.
- V4 PR run `47845092877` completed successfully on PR head `81192338961231a9c7f81148bf22e2f341f6ea67`; seven executable PR jobs passed, with the real-proxy job intentionally skipped for pull-request events.
- Candidate V4 run `47837166955` completed successfully on `98a217a98878eab3e009f76a55102efeb570791a`, including the real-proxy matrix.
- Post-merge push runs on the merge SHA `984d1108...` included legacy Tests run `47845740566` and V3 run `47845740716`; no V4 push run was present because of the workflow filter.
- The workflow filter correction is committed on this audit branch. The correction itself still needs CI validation.

## Audit boundary

This report records confirmed findings from repository tree inspection, selected implementation modules, packaging metadata, workflow configuration, and the V4 research/evaluation/release documents. It is not a line-by-line proof of all 243 tracked files, a formal concurrency proof, an exhaustive static-analysis scan, continuous dependency vulnerability monitoring, or a third-party review. The targeted internal technical audit and five findings are closed or remediated on `main`; independent external review remains deferred and is not claimed complete.


### TECH-05 — One barrier wait path accepted non-finite timeout values
- **Severity:** Low (input validation / deterministic test scheduling)
- **Evidence:** `AsyncBarrier.wait_until_reached` accepted NaN and infinite timeout values, while the other barrier wait methods already rejected non-finite values.
- **Impact:** Invalid timeout inputs could behave inconsistently across the scheduler API and undermine predictable timeout handling.
- **Fix on audit branch:** Added finite-number validation and made repeated abort calls idempotent, preserving the original abort reason. Added tests for NaN/infinite timeouts and repeated abort behavior.
- **Status:** Fix and tests passed in post-merge V4 run `47876712712`.
