# REMNANT V4 / PRISM-Cache — Release and Publication Package

**Status:** Candidate package in development; not a public V4 release.  
**Branch:** `remnant-v4-development`  
**Pull request:** [#15](https://github.com/trilochan-prabakar/REMNANT/pull/15) — keep open and draft pending explicit release approval.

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
- Research manuscript draft: [v4-research-paper.md](v4-research-paper.md)
- Reproduction entry point: [reproduce_v4_evaluation.sh](../scripts/v4/reproduce_v4_evaluation.sh)

## Release gates

A public V4 release is blocked until all gates below are explicitly reviewed:

1. **Source integrity:** full V1/V2/V3/V4 regression suite passes on the candidate; V4 package compiles; no unrelated changes or generated secrets are included. The latest verified branch-head run is [47817158102](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47817158102) on `ae9898cad20310ffd997400295ca7a5e37c981ed`; all seven V4 jobs passed, including clean-checkout reproduction, wheel/CLI smoke test, upstream Skipper regressions, cumulative A–E evaluation, and the real-proxy matrix.
2. **Real-proxy integrity:** the pinned Squid 7.8 / Skipper 0.28.36–0.28.37 / Trickster 2.2.0 matrix passed in run `47817158102` on `ae9898c`; consult that run's uploaded artifact for the exact matrix export and metadata. Preserve pinned versions, image digests, config hashes, origin fixture hashes, OS/architecture, trial seeds, recipient outcomes, and invalid reasons. Inconclusive outcomes remain inconclusive.
3. **Synthetic evaluation:** cumulative A–E artifact is retained with all attempts and per-recipient evidence. No A–D accuracy claims are made.
4. **Reproducibility:** a maintainer-operated Ubuntu WSL2 reproduction completed on source commit `835146a061d7e5635cdb9d289916070ce261191f` (Python 3.12.3): 523 tests passed, 150/150 cumulative A–E records were valid, and the two-record reference evaluation completed. The evidence was checksummed and committed in `ae9898c`. This is a second environment relative to GitHub Actions, but not an independent second operator. A separate second-operator reproduction remains outstanding. The WSL2 run does not reproduce the real-proxy Docker matrix.
5. **Security review:** the targeted internal review found body-free SQLite decisions, allowlisted event metadata, and canary hashing in proxy-matrix normalization. The importer accepts supplied JSON and selectively copies fields; it is not a universal sanitizer for arbitrary untrusted artifacts. Treat imported matrix JSON as trusted controlled experiment evidence. No raw bodies/canaries should be included in committed artifacts. Independent external security review remains outstanding.
6. **Documentation review:** ensure every phase status matches implementation/tests; separate synthetic evidence, upstream known-vulnerability reproduction, and unmodified proxy observations.
7. **Research review:** the targeted internal prior-art/source review is complete and supports only the narrowed integrated-methodology claim. It is not an exhaustive literature/patent search or independent scholarly review. Independent research scrutiny remains outstanding; no universal uniqueness or patentability claim is established.
8. **Packaging:** validate installation, CLI entry point, license, supported Python version, dependency constraints, release notes, and clean-checkout reproduction. The current package metadata intentionally remains `3.0.0` while V4 is unreleased; the `remnant-v4` console entry point is additive. Do not change the published V1–V3 package version as part of V4 candidate preparation.
9. **Approval:** obtain explicit release approval before creating a V4 tag, publishing a release, changing PR #15 out of draft, or merging it.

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

The script runs the full pytest suite, then the synthetic 30-repetition A–E evaluation and the labeled reference-dataset evaluation. Its initial pytest command may exercise Redis-backed tests that skip when Redis is unavailable; use the documented Redis 7 service for a complete regression reproduction. CI exercises this script from a clean checkout with Redis 7 available; the latest verified run is [47817158102](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47817158102). Real-proxy integration is a separate Docker-based workflow and its results are available in that run's matrix artifact.

## Current candidate provenance

- Current branch head at this documentation update: `ae9898cad20310ffd997400295ca7a5e37c981ed`.
- Latest verified V4 workflow: [47817158102](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47817158102), all seven jobs passed.
- Independent WSL2 execution used source commit `835146a061d7e5635cdb9d289916070ce261191f`; the generated evidence and reproduction record were subsequently committed in `ae9898c`.
- The package metadata remains version `3.0.0`; this is the existing V3 package version, not a V4 release identifier. V4 remains an unreleased branch candidate.
- PR #15 remains open, draft, and unmerged. No tag, release, merge, or publication is authorized by this checklist.

## Publication checklist

- [x] Maintainer-operated second-environment reproduction (Ubuntu WSL2; source commit 835146a; 523 tests; 150/150 valid A–E records; evidence committed/checksummed)
- [x] Current branch-head CI green, including full regression, clean-checkout reproduction, cumulative evaluation, package/CLI smoke test, upstream Skipper regressions, and real-proxy matrix (run 47817158102 on ae9898c; all seven V4 jobs passed)
- [ ] Independent second-operator reproduction
- [x] Targeted internal security/artifact review completed; importer trust-boundary limitation documented
- [x] Targeted internal prior-art review refreshed; independent scholarly review remains outstanding
- [x] Paper checked for unsupported claims and statistical overstatement; narrowed contribution and limitations retained
- [x] Real-proxy repetition and lifecycle limitations prominently stated
- [x] Package metadata, wheel build, CLI registration, and MIT license checked; V4 package version remains unreleased
- [ ] Explicit release approval obtained
- [ ] Only then: tag, publish, change PR draft state, and merge
