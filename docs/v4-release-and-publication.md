# REMNANT V4 / PRISM-Cache — Release and Publication Package

**Status:** Final V4.0.0 release candidate; publication follows final CI validation, PR merge, and tag creation.  
**Branch:** `remnant-v4-development`  
**Pull request:** [#15](https://github.com/trilochan-prabakar/REMNANT/pull/15) — final validation and merge are pending.

## Package contents

- Research and engineering specification: [v4-prism-cache-spec.md](v4-prism-cache-spec.md)
- Prior-art register and novelty caveats: [v4-prior-art-register.md](v4-prior-art-register.md)
- Canonical [12-phase completion roadmap](v4-phase-roadmap.md)
- Phase implementation records: [Phase 1](v4-phase-1.md), [2](v4-phase-2.md), [3](v4-phase-3.md), [4](v4-phase-4.md), [5](v4-phase-5.md), [6](v4-phase-6.md), [7](v4-phase-7.md), [8](v4-phase-8.md), [9](v4-phase-9.md), [10](v4-phase-10.md), and [11 evaluation](v4-evaluation.md)
- Final targeted prior-art, novelty, and claim review: [v4-final-research-review.md](v4-final-research-review.md)
- Evaluation methodology and metrics: [v4-evaluation.md](v4-evaluation.md)
- Executed A–E results: [v4-cumulative-ablation-results.md](v4-cumulative-ablation-results.md)
- Real-proxy research and pinned target matrix: [v4-proxy-research.md](v4-proxy-research.md)
- User/CLI guide: [v4-usage.md](v4-usage.md)
- Final technical research manuscript: [v4-research-paper.md](v4-research-paper.md)
- Reproduction entry point: [reproduce_v4_evaluation.sh](../scripts/v4/reproduce_v4_evaluation.sh)

## Release gates

The V4.0.0 public release follows after the candidate passes all required CI workflows, PR #15 is merged into main, and the v4.0.0 tag and GitHub release are published.

1. **Source integrity:** full V1/V2/V3/V4 regression suite passes on the candidate; V4 package compiles; no unrelated changes or generated secrets are included. The latest verified candidate-head run is [47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955) on `98a217a98878eab3e009f76a55102efeb570791a`; all seven V4 jobs passed, including clean-checkout reproduction, wheel/CLI smoke test, upstream Skipper regressions, cumulative A–E evaluation, and the real-proxy matrix.
2. **Real-proxy integrity:** the pinned Squid 7.8 / Skipper 0.28.36–0.28.37 / Trickster 2.2.0 matrix passed in run `47837166955` on `98a217a`; consult that run's uploaded artifact for the exact matrix export and metadata. Preserve pinned versions, image digests, config hashes, origin fixture hashes, OS/architecture, trial seeds, recipient outcomes, and invalid reasons. Inconclusive outcomes remain inconclusive.
3. **Synthetic evaluation:** cumulative A–E artifact is retained with all attempts and per-recipient evidence. No A–D accuracy claims are made.
4. **Reproducibility:** a maintainer-operated Ubuntu WSL2 reproduction completed on source commit `835146a061d7e5635cdb9d289916070ce261191f` (Python 3.12.3): 523 tests passed, 150/150 cumulative A–E records were valid, and the two-record reference evaluation completed. The evidence was checksummed and committed in `ae9898c`. This is a second environment relative to GitHub Actions, but not an independent second operator. A second-operator reproduction is recommended before paper submission or stronger external claims, but is not a blocker for completing this B.Tech engineering project. The WSL2 run does not reproduce the real-proxy Docker matrix.
5. **Security review:** the targeted internal review found body-free SQLite decisions, allowlisted event metadata, and canary hashing in proxy-matrix normalization. The importer accepts supplied JSON and selectively copies fields; it is not a universal sanitizer for arbitrary untrusted artifacts. Treat imported matrix JSON as trusted controlled experiment evidence. No raw bodies/canaries should be included in committed artifacts. Independent external security review is recommended before making broader external security-assurance claims; it is not a B.Tech project-completion blocker.
6. **Documentation review:** completed for the current candidate package. Phase status, source-vs-synthetic evidence, upstream known-vulnerability reproduction, unmodified proxy observations, CI provenance, and novelty limitations are recorded separately.
7. **Research review:** the targeted internal prior-art/source review is complete and supports only the narrowed integrated-methodology claim. It is not an exhaustive literature/patent search or independent scholarly review. Independent scholarly review is recommended before paper submission; it is not a B.Tech project-completion blocker. No universal uniqueness or patentability claim is established.
8. **Packaging:** validate installation, CLI entry point, license, supported Python version, dependency constraints, release notes, and clean-checkout reproduction. The V4 release candidate sets package metadata to `4.0.0`; this does not alter the already-published V1/V2/V3 tags or source history. The `remnant-v4` console entry point remains additive.
9. **Release execution:** after all required CI checks pass, mark PR #15 ready for review, merge it into main, create the `v4.0.0` tag on the merge commit, and publish the GitHub release with the V4 changelog and research/demo links.

## Known evidence boundaries

- The A–E cumulative experiment is a synthetic harness experiment, not a real-proxy benchmark.
- A–D redact oracle outcomes and cannot support detector accuracy metrics.
- The E 30/30 result is conditional on one controlled fault and one shared execution environment; it is not a universal accuracy estimate.
- Identity response fingerprints do not prove cache-key membership.
- Real-proxy adapters claim only observations supported by their evidence contracts. Unsupported internal lifecycle phases are not inferred.
- The Skipper 0.28.36 black-box observations remain INCONCLUSIVE where recipient proof is insufficient, despite separate upstream reproduction of the known vulnerability.
- The 5-trial-per-target real-proxy matrix is exploratory and below the documented 10/30 repetition targets.
- Hash-chain evidence is not an external signature or immutable storage anchor.

## Reproducible commands

From a clean Python 3.12 environment:

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
bash scripts/v4/reproduce_v4_evaluation.sh
```

The script runs the full pytest suite, then the synthetic 30-repetition A–E evaluation and the labeled reference-dataset evaluation. Its initial pytest command may exercise Redis-backed tests that skip when Redis is unavailable; use the documented Redis 7 service for a complete regression reproduction. CI exercises this script from a clean checkout with Redis 7 available; the latest verified implementation-candidate run is [47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955). Real-proxy integration is a separate Docker-based workflow and its results are available in that run's matrix artifact.

## Current candidate provenance

- V4.0.0 package/release-candidate commit: `cd30fa268ca14b6d22c58d70f15feb9596c655e4` (version metadata, changelog and release-candidate README; executable V4 implementation unchanged).
- Latest fully completed implementation workflow: [47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955), all seven jobs passed. The 4.0.0 release-candidate CI is running against the updated package metadata.
- Evidence artifacts from that run: real-proxy matrix `16067433588` (SHA-256 `4fd4870759b7e4d52cc7a778ba29210f5c3fe8d41949525bf3c99d6caeed31bd`); cumulative A–E `16067376484` (SHA-256 `22ef3679e60fc18308aa236038d2c5fd160c540cfd588cdebe60cfddc1b2b8f9`); clean-checkout reproduction `16066404646` (SHA-256 `746636ba2fdff6bd984756eade15047e65f8e4f227709677d6b7043debe74b0e`).
- Independent WSL2 execution used source commit `835146a061d7e5635cdb9d289916070ce261191f`; the generated evidence and reproduction record were subsequently committed in `ae9898c`.
- The package metadata is set to `4.0.0` for the V4 release candidate. The published V3.0.0 tag remains preserved.
- PR #15 remains open, draft, and unmerged while final 4.0.0 CI is running. The original plan's release sequence is merge, tag `v4.0.0`, and publish the GitHub release.

## Publication checklist

- [x] Maintainer-operated second-environment reproduction (Ubuntu WSL2; source commit 835146a; 523 tests; 150/150 valid A–E records; evidence committed/checksummed)
- [x] Latest implementation-candidate CI green, including full regression, clean-checkout reproduction, cumulative evaluation, package/CLI smoke test, upstream Skipper regressions, and real-proxy matrix (run 47837166955 on `98a217a`; all seven V4 jobs passed)
- [ ] Recommended before paper submission or stronger external claims: independent second-operator reproduction
- [x] Targeted internal security/artifact review completed; importer trust-boundary limitation documented
- [x] Targeted internal prior-art review refreshed; independent scholarly review is recommended before paper submission
- [x] Paper checked for unsupported claims and statistical overstatement; narrowed contribution and limitations retained
- [x] Real-proxy repetition and lifecycle limitations prominently stated
- [x] Package metadata set to 4.0.0, wheel build, CLI registration, and MIT license checked; public tag/release still pending
- [ ] User has instructed completion according to the original plan, including public release; final merge/tag/release execution follows passing CI
- [ ] After all final CI checks pass: mark PR ready, merge, tag `v4.0.0`, and publish the GitHub release
