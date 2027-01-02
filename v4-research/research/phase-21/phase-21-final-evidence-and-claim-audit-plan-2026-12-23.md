# REMNANT V4 Research — Phase 21: Final Evidence and Claim Audit

**Status:** Protocol frozen; execution pending.  
**Scope:** Repository-wide audit of the completed V4 research track through Phase 20. This is an evidence and wording audit, not a new proxy experiment.

## 1. Objectives

1. Build a complete phase-by-phase evidence index for Phases 1–20.
2. Maintain a claim ledger that separates recipient-visible outcomes, proxy-internal attachment evidence, interpretation and limitations.
3. Verify every indexed evidence path exists in the branch.
4. Verify internal links in the V4 research README and adapter README.
5. Reconcile the machine-readable Phase 20 summary against its acceptance totals.
6. Review the Phase 10 manuscript's publication status and novelty language.
7. Confirm the repository's version boundary: V4.0.0 is the released project version; the active PR #20 work (stacked on PR #19) is the V4 research continuation.
8. Record the PR #19 and PR #20 states without merging, closing or publishing anything.

## 2. Evidence model

The audit distinguishes:
- **Recipient outcome evidence:** the runner/oracle records the response actually observed by each synthetic recipient and validates its expected representation.
- **Direct attachment evidence:** an instrumented proxy call-site event that records registration with a specific in-flight operation.
- **Correlated/inferred attachment evidence:** origin counts, cache metrics, timing, VSL and response correlation; these do not establish the identity of internal followers.
- **No attachment evidence:** only client/origin observations or unsupported schedules.

Grade A is reserved for direct Trickster ProgressiveCollapseForwarder.AddClient registration in Phase 19. It is not a complete-stream-delivery grade. ATS remains C/U; Varnish remains C; NGINX/Squid remain C/U according to the adapter registry. Recipient outcomes may be strong even when internal attachment evidence is absent.

## 3. Frozen audit inputs

- `evidence-index.yaml`: phase-level status and primary evidence references.
- `claims-ledger.yaml`: bounded claims, evidence type/grade, scope, allowed wording and prohibited extensions.
- Phase 19 execution audit and Phase 20 execution audit.
- Phase 20 machine-readable result summary.
- V4 research README and adapter README.
- Phase 10 manuscript, related-work update and final audit.

## 4. Acceptance gates

Phase 21 closes only if:
1. Every phase 1–20 has one explicit status and at least one primary evidence path.
2. Every indexed path exists in the current branch.
3. Every claim has evidence paths, a defined scope, explicit limitations and allowed wording.
4. No claim upgrades client-visible outcomes into proof of internal attachment.
5. Phase 20 totals reconcile to 180/180 trials and 540/540 valid recipient rows, with zero invalid rows/timeouts/unauthorized reuse.
6. All internal links in the V4 research README and adapter README resolve.
7. The manuscript is still labelled an internal-review draft, not submitted or accepted.
8. The released V4 baseline and current V4 research scope are distinguished.
9. PR #19 and PR #20 remain open, draft and unmerged; no merge, release or tag operation is performed.
10. Python/Rust tests, lint and the independent audit script pass.

A failed gate is recorded and fixed at its source; acceptance criteria are not weakened. No experiment result is altered or silently excluded.

## 5. Output

- `phase-21-final-evidence-and-claim-audit-2026-12-23.md`
- `phase21-audit-results.json`
- `claims-ledger.yaml`
- `evidence-index.yaml`
- `audit_claims.py` and regression tests
- A dedicated GitHub Actions workflow

Phase 22 is reserved for manuscript finalization, release preparation and repository-side closure. No Phase 23 is planned.
