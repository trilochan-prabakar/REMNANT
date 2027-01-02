# REMNANT V5 — Phase 10 Plan and Closeout

**Phase:** 10 — Research synthesis, reproducibility package and publication preparation  
**Status:** Repository-side closeout package prepared; external submission and release publication remain separate authorization steps  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**Pull request:** [#18](https://github.com/trilochan-prabakar/REMNANT/pull/18) — keep open, draft and unmerged

## 1. Objective

Phase 10 consolidates the completed V5 engineering and bounded experimental work into a coherent, auditable research package. It does not add a new proxy experiment, rewrite earlier acceptance criteria, or turn an invalid/unsupported schedule into a successful result.

The deliverables are:

1. A complete manuscript draft that incorporates the Phase 5–9 evidence and has an explicit claim boundary.
2. A focused related-work update that distinguishes standards, peer-reviewed research, security guidance and vendor implementation documentation.
3. A consolidated evidence and artifact index with workflow IDs, artifact IDs, digests and limitations.
4. Reproduction instructions that start from immutable source/configuration provenance and preserve invalid/inconclusive records.
5. Updated V5 and repository README status, plus a final Phase 10 audit.

## 2. Scope and research questions

The paper retains the candidate research title:

**Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing**

The work addresses two related but distinct experimental tracks:

- **Track A — Concurrent response reuse:** How do tested proxy configurations handle cohorts with heterogeneous application eligibility and recipient-specific representations at client-observable response phases?
- **Track B — Trusted identity and claimed context:** In the tested Nginx adapter, do authenticated tenant/plan values rather than client-claimed values determine cache partition and representation context, and does an intentionally claim-keyed negative control reproduce wrong-representation delivery?

Track B is reported separately from the cross-proxy request-coalescing study. It must not be presented as a multi-proxy trusted-identity evaluation.

## 3. Phase 10 work packages

| Work package | Required output | Exit condition |
|---|---|---|
| P10.1 Evidence freeze | Consolidated evidence index | Every reported result has an exact source, run, artifact and limitation |
| P10.2 Related work | Updated literature and standards review | Overlaps and novelty boundaries stated without unsupported priority claims |
| P10.3 Manuscript | Full internal-review draft | Method, results, threats, references and reproduction are present |
| P10.4 Reproducibility | Reproduction and artifact guide | Exact source revisions and workflows identified; no claim of independent reproduction unless performed |
| P10.5 Documentation | V5 README and root README aligned | Phase status and links are current; obsolete “pending” text removed |
| P10.6 Final audit | Phase 10 closeout | Scope, unresolved items, branch/PR state and release boundary recorded |

## 4. Frozen evidence and interpretation rules

- A successful GitHub Actions workflow means the workflow's declared checks completed. It does not mean every experiment scheduled by that workflow was a correctness pass.
- A result is included only where a complete recipient-level analysis and the required raw evidence exist.
- A workflow artifact must be inspected and its digest verified before it is described as audited.
- Leader rows intentionally marked inconclusive are not counted as follower passes or failures.
- Recipient rows in the same trial are correlated. The trial/cohort is the independent unit for trial-level proportions.
- Client-visible body/status outcomes are distinct from internal follower attachment. Only the instrumented Trickster PCF AddClient control provides direct registration evidence at the named call site; registration is not proof of complete stream delivery.
- Nginx Phase 9 shared-origin correlation is inferred evidence, not direct internal follower-attachment proof.
- The claim-keyed I06 arm is a deliberately unsafe synthetic negative control, never a deployment recommendation.
- Phase 7 Varnish T2 barrier failures remain visible and unresolved. They are not erased by successful diagnostic variants.
- Phase 5–7 proxy results are configuration- and version-specific. Do not call any proxy product universally vulnerable or safe.
- Do not pool counts across phases or distinct experiment strata as if they were one independent sample.

## 5. Manuscript and novelty position

The manuscript may describe the integrated evaluation method: controlled client-visible phase scheduling, heterogeneous recipient cohorts, independent protocol/application/representation checks, per-recipient expected-body verification, explicit evidence grades, and preservation of invalid/unsupported outcomes.

Request collapsing, waiting lists, streaming miss, cache-key partitioning, tenant isolation and cache-deception testing are established topics. The manuscript must not claim novelty for those individual mechanisms. The candidate contribution is the specific integrated recipient-level experimental and evidence methodology. The focused literature review is not a systematic review or proof of priority; absolute novelty and patentability are not claimed.

## 6. Release and publication boundary

Phase 10 prepares a reviewable research package. It does not authorize:
- merging PR #18;
- closing or converting PR #18 from draft;
- creating a public V5 release or tag;
- claiming peer review, external replication, acceptance or publication;
- claiming the full E01–E10 × proxy × phase matrix is complete.

PR #18 must remain open, draft and unmerged. Any public release or submission requires a separate decision after technical review, author/contribution confirmation, target-venue selection and any venue-specific artifact/ethics requirements.

## 7. Deliverables

- [Full V5 research manuscript](remnant-v5-research-manuscript-2026-12-21.md)
- [Related-work and standards update](phase-10-related-work-update-2026-12-21.md)
- [Evidence and artifact index](phase-10-evidence-and-reproduction-index-2026-12-21.md)
- [Final Phase 10 audit](phase-10-final-audit-2026-12-21.md)

## 8. Exit decision

Phase 10 repository preparation is complete when all four documents exist, the V5 README points to them and accurately summarizes the executed work, and the final audit confirms that no unsupported result was promoted.

**External publication and public release are not Phase 10 repository tasks and are not represented as complete.**
