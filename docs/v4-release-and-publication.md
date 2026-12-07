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

1. **Source integrity:** full V1/V2/V3/V4 regression suite passes on the release candidate; V4 package compiles; no unrelated changes or generated secrets are included. The latest current-head run is [47811731533](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47811731533) on `2eba0bc561f27fa0ccb4b2bccb3f1c5002e499b1`; all seven V4 jobs passed, including clean-checkout reproduction and the real-proxy matrix. The companion [general Tests](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47811741139) and [V3 Tests](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47811741203) workflows also passed.
2. **Real-proxy integrity:** the same current-head run [47805290996](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47805290996) completed the pinned matrix successfully on `52fdbc6`; artifact `16053946347` is the matrix export. The clean-checkout reproduction artifact is `16053357516` and cumulative A–E artifact is `16051494558`. Pinned versions, image digests, config hashes, origin fixture hashes, OS/architecture, trial seeds, recipient outcomes, and invalid reasons must remain preserved. Inconclusive outcomes remain inconclusive.
3. **Synthetic evaluation:** cumulative A–E artifact is retained with all attempts and per-recipient evidence. No A–D accuracy claims are made.
4. **Reproducibility:** a second clean environment follows the documented commands and obtains compatible evidence. Record environment differences rather than silently normalizing them.
5. **Security review:** verify no credentials, raw cookies, canary values, private response bodies, local paths, or sensitive environment data leak into committed artifacts or public logs.
6. **Documentation review:** ensure every phase status matches implementation/tests; separate synthetic evidence, upstream known-vulnerability reproduction, and unmodified proxy observations.
7. **Research review:** targeted prior-art review and independent scrutiny of novelty claims; no novelty claim is published as established without support.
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

The script runs the full pytest suite, then the synthetic 30-repetition A–E evaluation and the labeled reference-dataset evaluation. Its initial pytest command may exercise Redis-backed tests that skip when Redis is unavailable; use the documented Redis 7 service for a complete regression reproduction. The CI workflow now exercises this exact script from a clean checkout with Redis 7 available; that job passed on `52fdbc6`. Real-proxy integration is a separate Docker-based workflow and must be run with the pinned integration workflow and its isolated targets.

## Publication checklist

- [ ] Independent clean-environment reproduction
- [x] Current-head CI green, including full regression, clean-checkout reproduction, cumulative evaluation, and real-proxy matrix (run 47811731533; all seven V4 jobs passed)
- [ ] Independent second-operator / second-environment reproduction
- [ ] Security and artifact sanitization audit
- [ ] Prior-art review refreshed and independently checked
- [ ] Paper reviewed for unsupported claims and statistical overstatement
- [ ] Real-proxy repetition limitations prominently stated
- [ ] Release notes and version metadata checked
- [ ] Explicit release approval obtained
- [ ] Only then: tag, publish, change PR draft state, and merge
