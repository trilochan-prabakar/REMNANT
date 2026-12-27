# Phase 4 — Python Analysis and Deterministic Oracle

## Delivered

- Python 3.11+ package with a CLI and a deterministic rule-based oracle.
- Reads the Phase 1 YAML scenario, Rust `recipient-results.json`, runner event JSONL and Go-origin event JSONL.
- Emits one result per recipient, phase and repetition, including eligibility, response source, status, body digest/length, header fingerprint, completion, trial validity, evidence grade and rule trace.
- Separates HTTP protocol eligibility from application-level principal/tenant policy.
- Adds tests for no-store, private, no-cache, Vary mismatch/unknown, Authorization sharing, Set-Cookie treatment, tenant isolation and directive parsing.
- Adds an isolated Python CI workflow.

## Standards semantics encoded

- `no-store` prohibits storage and use to satisfy another request.
- Unqualified `private` prohibits shared-cache storage.
- `no-cache` is conditional on successful validation; it is not collapsed into no-store.
- `Vary: *` and mismatched nominated request values block reuse; missing captured values remain unknown.
- Authorization requests require an applicable explicit shared-cache permission directive in the modeled baseline. This check is conservative and does not claim to encode every RFC condition.
- Set-Cookie alone is not treated as a universal prohibition.
- Tenant/principal policy remains an explicit experiment rule, not an HTTP requirement.

## Evidence and claim boundaries

The current runner records the origin request identifier observed in each response. Equal identifiers support a correlated response-path inference (grade C), not proof that a particular follower joined an internal proxy flight. The oracle therefore never emits an A/B attachment claim from these artifacts. Origin request count is not treated as proof of attachment.

The current runner result schema does not capture request-specific validation exchanges or a configurable response-header comparison allowlist. Accordingly, no-cache remains conditional absent explicit validation evidence, and the oracle records a header fingerprint without claiming semantic header equivalence. Custom frozen application rules and proxy-specific protocol semantics remain unknown until separately versioned rules are supplied.

Trial validity is separate from recipient outcome. Missing/invalid logs do not become proxy defects. The leader is the baseline source response, not a follower reuse candidate.

## Verification

CI workflow: `.github/workflows/v4-research-analysis-python.yml`. The workflow installs the package, runs Ruff and pytest on Python 3.12. The run must complete successfully before Phase 4 is marked CI-verified.

## Known next refinements

1. Extend runner artifacts with explicit validation exchange records and request-header snapshots.
2. Add scenario-defined relevant response-header allowlists and per-recipient expected representation identifiers.
3. Add statistical aggregation only after the oracle's classification contract is validated against fixtures.
4. Add proxy-native attachment adapters; retain grade C/U when no direct attachment signal exists.
