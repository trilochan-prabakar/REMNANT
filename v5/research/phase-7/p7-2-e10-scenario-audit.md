# Phase 7 — E10 Scenario Audit and Control Coverage

**Date:** 2026-12-10  
**Audited branch head before Phase 7 plan commit:** `8b96da35775d2abf5c9858a36813179914216902`  
**Plan commit:** `e3fc00d65d25059b7722d84f5f084c17fa8cddda`

## Finding

The P7.2 implementation gap is smaller than initially suspected. Recipient-specific progressive body generation already exists in the Go origin, is configured by the Rust runner through `chunk_variants_by_context`, and is covered by Rust parser/validation tests and Python expected-body-hash tests.

Existing scenarios:
- `E10-mixed-eligibility-progressive.example.yaml`: mixed same-tenant/cross-tenant cohort, cacheable `public, max-age=60`, three deterministic chunks, T1.
- `E10-mixed-eligibility-progressive-t2.example.yaml`: same control structure, T2.
- `pilot-single-recipient.example.yaml`: no-follower cold-miss baseline.
- `pilot-homogeneous-eligible.example.yaml`: equivalent eligible cohort.
- `pilot-mixed-tenant.example.yaml`: heterogeneous tenant policy at T0.

The two progressive E10 files use tenant-specific chunk variants, but their response directive is explicitly shareable. Therefore the protocol-level response is cache-eligible, while the cross-tenant follower is application-ineligible. This is a valid way to isolate application policy from protocol eligibility; it is not a treatment where the response itself is HTTP-ineligible.

## Existing implementation facts

- Go accepts `chunk_variants_by_header` and selects a recipient-specific chunk sequence from synthetic context headers.
- Rust maps `chunk_variants_by_context` into those per-header variants and preserves all three chunk barriers.
- The Python oracle derives expected body SHA-256 from the selected recipient's full chunk sequence.
- Scenario tests already assert that progressive E10 T1/T2 variants parse and preserve chunk count.
- Existing origin tests verify T1 body gating and T2 later-chunk gating.

## Gaps remaining

1. The current E10 progressive controls cover one application-policy distinction (same tenant vs cross tenant), not a broad factorial separation of protocol-ineligible and application-ineligible recipients.
2. The current E10 files are five-repetition pilot fixtures. They do not establish confirmatory findings.
3. A scenario's per-recipient body variants let the oracle detect representation correctness, but a shared-cache implementation may legitimately deliver the leader's representation only to eligible recipients. Ineligible recipients must receive the proper independent response or another explicitly permitted path.
4. Current scenario context is passed as request headers. Proxy cache-key/Vary treatment remains adapter-specific and must be recorded in provenance.
5. The current Go origin logs origin request arrival but does not expose proxy-internal attachment.

## Phase 7 decision

Do not modify Go/Rust scenario contracts yet. The existing machinery is sufficient to run an initial E10 pilot. First add an explicit control suite around the current fixture and prove that the deterministic oracle classifies all recipients as intended under both successful and deliberately faulty result fixtures. Only extend the runner/origin contract if that exercise reveals a concrete missing observable or response model.

## Acceptance for P7.2 control suite

- Existing five pilot scenarios remain unchanged.
- Existing E10 T1 and T2 remain unchanged and are included in parse/validation regression.
- New controls must be additive and clearly named; do not silently change E01–E10 semantics.
- Each control has a documented protocol eligibility and application eligibility expectation.
- A deliberately wrong-tenant body must be classified as a representation/policy failure by the oracle.
- A correct independent response for an ineligible recipient must not be misclassified as unsafe reuse.
- No attachment claim can be derived from recipient result hashes or origin request counts.
