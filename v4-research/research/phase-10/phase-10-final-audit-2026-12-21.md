# REMNANT V4 Research — Phase 10 Final Audit and Closeout

**Date:** 2026-12-21  
**Phase:** 10 — Research synthesis, reproducibility package and publication preparation  
**Branch:** research/v5-phase-6-advanced-proxies  
**PR:** [#18](https://github.com/trilochan-prabakar/REMNANT/pull/18)

## 1. Closeout decision

**Phase 10 repository-side research preparation is complete.** The manuscript, focused related-work update, evidence/reproduction index and final project status are assembled in the repository. The manuscript is a consolidated internal-review draft, not a submitted, accepted or externally reviewed paper.

This closeout does not merge PR #18, publish a separate versioned release, create a release tag, or claim independent external replication. PR #18 remains open, draft and unmerged.

## 2. Deliverable audit

| Deliverable | Path | Status |
|---|---|---|
| Phase 10 plan | phase-10-plan.md | Complete |
| Consolidated research manuscript | remnant-v5-research-manuscript-2026-12-21.md | Complete as internal-review draft |
| Related-work and standards update | phase-10-related-work-update-2026-12-21.md | Complete as focused review |
| Evidence and reproduction index | phase-10-evidence-and-reproduction-index-2026-12-21.md | Complete |
| Final audit | phase-10-final-audit-2026-12-21.md | Complete |
| Machine-readable bibliography | references.bib | Complete |
| Pre-submission readiness checklist | phase-10-pre-submission-readiness-checklist.md | Prepared for author/venue decisions |

## 3. Research status carried into the manuscript

### Engineering and adapter foundation
- Phases 1–4 specify and implement the research model, Go controlled origin, Rust runner and Python recipient oracle.
- Phase 5 integrated NGINX, Squid and Trickster adapters. The audited pilot contains 75 reports and 3,775 valid recipient rows. The extended E01–E10 matrix was not completed.
- Phase 6 integrated Varnish 9.1.0 and Apache Traffic Server 10.2.1. The bounded campaign and 100-repetition T0 controls were audited. Varnish T2 did not produce a complete analysis report in the original Phase 6 schedule; ATS T1/T2 used correct fallback paths in the tested schedules.

### Cross-proxy E10 evaluation
- Phase 7 produced eight valid five-trial cells across Varnish, ATS and Trickster Progressive: 40 valid trials and 120 valid recipient rows.
- The separate Varnish T1 confirmatory campaign covered four cells × 100 trials. The unpartitioned baseline produced unauthorized reuse in 100/100 mixed and 100/100 all-ineligible trials; the tenant-partitioned VCL produced 0/100 such trials in both cohorts and retained same-tenant reuse.
- Varnish T2 remains intermittent and unresolved. NGINX and selected standard Trickster E10 schedules remain observationally unsupported in the relevant campaigns.
- Trickster PCF AddClient instrumentation directly observed client registration at the named call site. This is registration evidence, not complete-stream proof.

### Trusted identity and claimed context
- Phase 8 completed a bounded five-repetition I03 trusted-identity NGINX pilot and invalid-credential warm-cache control.
- Phase 9 completed the five-repetition I01–I06 pilot and the frozen 30-repetition confirmatory protocol. I01–I04 met their expected recipient outcomes; I05 rejected all 30 invalid replays after warm-up with zero protected-origin requests; I06 reproduced 30/30 wrong-representation outcomes in the isolated claim-keyed negative control.
- This track is specific to the synthetic NGINX adapter. It does not prove direct NGINX internal follower attachment or production authentication security.

## 4. Claim audit

The manuscript and index preserve these boundaries:

1. Request collapsing, waiting lists, streaming miss, cache-key partitioning and tenant isolation are established prior art.
2. The proposed contribution is the integrated recipient-level differential evaluation and evidence methodology. Absolute novelty and priority are not claimed.
3. The full E01–E10 × proxy × phase matrix is not complete.
4. T0/T1/T2 are client-observable barriers, not universal proxy-internal states.
5. Shared origin IDs, one origin request per trial, cache HIT headers, matching bodies and timing are not direct proof of internal follower attachment.
6. Only the separate Trickster PCF instrumentation supports a direct AddClient registration claim, and it does not prove complete stream delivery.
7. The NGINX trusted-identity findings are synthetic and configuration-specific.
8. The I06 claim-keyed arm is an unsafe synthetic negative control, not a deployment configuration or a real-world vulnerability claim.
9. Invalid, incomplete, timed-out and unsupported schedules remain documented and are not counted as successful recipient outcomes.
10. No performance causality, universal security rate or production deployment guarantee is claimed.

## 5. Reproducibility audit

The evidence index records the principal Phase 5–9 workflow runs, artifact IDs and SHA-256 digests. The Phase 9 confirmatory artifact ZIP was downloaded, independently hashed and inspected; its digest matched the GitHub artifact digest. The index distinguishes automated reruns from independent second-operator or external replication.

A clean-checkout reproduction must use the source revision, scenario/configuration hashes, image digests and runtime recorded by each artifact. Running the current branch head is not a substitute for reproducing an older source revision.

## 6. Outstanding items outside Phase 10 repository closeout

These remain external or follow-on activities and are not represented as complete:
- independent second-operator reproduction;
- expanded systematic scholarly screening and expert novelty review;
- external technical/security review;
- final author list and contribution statements;
- target journal/conference selection and venue-specific formatting;
- final human review of the manuscript and references;
- public separate versioned release after explicit merge/release authorization.

The original Varnish T2 mechanism and the broader unsupported proxy/phase matrix remain research limitations, not hidden closeout tasks.

## 7. Pull request and release state

- PR #18: open.
- Draft: yes.
- Merged: no.
- Release/tag: none created by Phase 10.
- No merge, PR closure, release or tag operation was performed.

## 8. Final disposition

**Phase 10 is closed for repository-side research synthesis and publication preparation.** The REMNANT V4 research package is organized for internal technical review, with evidence provenance, claim boundaries and reproduction steps recorded. External publication and public release require separate authorization and review.
