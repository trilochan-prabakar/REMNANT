# REMNANT V5 — Phase 11 Plan

**Phase:** 11 — Varnish T2 follower-count and eligibility isolation  
**Status:** Pilot complete; confirmatory campaign pending  
**Date opened:** 2026-12-21  
**Branch:** `research/v5-phase-6-advanced-proxies`

## 1. Why Phase 11 exists

The original ten-phase roadmap is closed. Phase 11 is an additive research extension, not a retroactive change to that roadmap.

The Varnish T2 record contains an unresolved distinction: the leader's first body chunk sometimes reaches Varnish but is not delivered to the client before the runner barrier, while successful trials can still reveal recipient-level tenant-isolation failures. Prior experiments varied connection reuse, cache bypass, streaming state and chunk size, but did not isolate follower count and eligibility in a single controlled matrix.

The existing Phase 7 workflow already contains four additive 8 KiB T2 scenarios. Phase 11 adopts those as a pilot and establishes a frozen confirmatory protocol.

## 2. Research question

Under the pinned Varnish 9.1.0 adapter and the recorded unpartitioned test VCL, how do (a) follower count and (b) follower application eligibility relate to client-visible T2 barrier completion and recipient representation correctness?

This is a configuration-specific question. It is not a product-wide Varnish security assessment.

## 3. Frozen cohort matrix

All four cells use the same origin response profile, 8 KiB first-chunk fixture, T2 barrier, timeouts and Varnish adapter. Each trial uses a unique experiment identifier/cold cache key.

| Cell | Followers | Expected application eligibility |
|---|---|---|
| V11-NONE | none | leader only |
| V11-SAME | one same-tenant follower | eligible |
| V11-CROSS | one cross-tenant follower | ineligible |
| V11-BOTH | one same-tenant and one cross-tenant follower | mixed |

The leader is tenant A. The same-tenant follower is tenant A. The cross-tenant follower is tenant B. The tested VCL is deliberately the existing unpartitioned baseline; this phase is a diagnostic characterization, not a mitigation test.

## 4. Pilot baseline

The pilot is audited in [Phase 11 pilot execution and evidence audit](phase-11-pilot-execution-and-evidence-audit-2026-12-21.md).

- Workflow run: 50821085358.
- Artifact: 17446647038.
- Artifact SHA-256: `b25a7495d6ed4319445fd737ec5362aea032d2bed39aed15119dc35eb305e3a7`.
- 14 valid reports from 20 scheduled attempts; six attempts did not produce analysis reports.
- Valid follower outcomes: seven same-tenant `correct_reuse`; six cross-tenant `unauthorized_reuse`.
- Attachment evidence remains grade C/inferred, not direct Varnish waiter-registration evidence.

## 5. Confirmatory protocol

The confirmatory protocol will be frozen before dispatch and will use:

- 30 scheduled attempts per cell (120 total), with no outcome-based early stopping.
- Preserve every failed, timed-out, incomplete or invalid attempt. Do not silently replace invalid attempts.
- Report the scheduled-attempt denominator, valid-trial denominator, incomplete/invalid count and recipient outcomes separately for each cell.
- For each valid report, verify expected body digest, response completion, recipient count, phase and policy dimensions.
- Keep barrier validity and recipient correctness as separate dependent variables.
- Preserve exact source revision, Varnish image/platform digest, Compose/VCL/scenario hashes, raw runner/origin events, VSL and TCP evidence where captured.
- Do not infer internal waiter attachment from shared origin IDs, one backend request, cache status, timing or matching response bytes.
- Report descriptive proportions and Wilson intervals only with trial as the unit; do not treat recipient rows within one cohort as independent trials.

### Acceptance gates

1. All four scenario definitions validate with the current Rust runner.
2. The campaign manifest declares exactly 30 attempts per cell and four distinct cohort shapes.
3. Each scheduled attempt has a unique experiment/cache identifier.
4. A valid trial has complete runner and origin evidence plus a deterministic oracle report.
5. Every follower's representation digest is checked against its own expected context.
6. Invalid attempts remain in the published denominator and archive.
7. Summary counts independently reconcile to raw per-attempt reports.
8. Claims remain limited to the pinned image, VCL and fixture.

A workflow-level green result is not a substitute for these gates.

## 6. Analysis questions

- Does the no-follower control show whether the leader-only barrier itself is unstable?
- Does one same-tenant follower change barrier validity relative to no followers?
- Does one cross-tenant follower change barrier validity relative to same-tenant-only?
- In the mixed cohort, are same-tenant and cross-tenant recipient outcomes divergent within the same valid trial?
- Are incomplete attempts associated with follower count or eligibility in a way that is stable enough to motivate a mechanism-specific follow-up? Do not infer causality from this pilot alone.

## 7. Out of scope

- No change to V1–V4 or frozen E01–E10 semantics.
- No proxy product vulnerability claim.
- No claim of direct Varnish internal waiter attachment.
- No assumption that backend-close, client-close, pass-through or chunk-size changes are fixes.
- No performance/overhead claim.
- No production tenant-isolation guarantee.

## 8. Exit criteria and next decision

Phase 11 closes only after the confirmatory artifact is independently hashed and audited, all four cells are reconciled to raw evidence, and the manuscript/evidence index are updated with the bounded result and limitations.

If the confirmatory schedule remains too invalid to answer the research question, Phase 11 will close with an explicit unresolved finding and a mechanism-specific next experiment. We will not relax barriers or acceptance rules to manufacture a passing result.
