# Trusted identity versus client-claimed context — experiment design (2026-12-20)

## Why this is the next experiment

The tenant-keyed and tenant+plan-keyed Nginx treatments showed that cache-key partitioning changes recipient outcomes when the key includes the tested response-affecting dimensions. Both treatments currently consume `X-Remnant-Context-*` headers supplied by the runner. Those headers are client-controlled in the current harness. The existing results therefore do not establish that a real deployment can safely derive tenant or plan identity from those values.

The next experiment must separate three things that are currently conflated:

1. **Authenticated identity** — the principal, tenant and plan resolved by a trusted authentication component from a synthetic credential.
2. **Client-claimed context** — request headers supplied by the client and potentially forged or stale.
3. **Cache partition context** — the canonical identity/context values actually used by the cache key and forwarded to the origin.

No spoofing-resistance claim should be made until these are represented independently in the scenario, runner, origin and oracle.

## Proposed architecture

Use an Nginx `auth_request` subrequest to a dedicated synthetic identity-authority service before cache lookup.

1. The runner sends a synthetic bearer credential and separately sends client-claimed context headers.
2. Nginx invokes an internal authentication subrequest. The identity authority validates the bearer credential against an explicit scenario-defined credential map. It must not trust the claimed tenant/principal/plan headers.
3. On success, the authority returns canonical synthetic identity fields in response headers, for example `X-Remnant-Authenticated-Tenant`, `X-Remnant-Authenticated-Principal` and `X-Remnant-Authenticated-Plan`. On unknown or invalid credentials it returns 401/403 and the protected request must not reach the cache/origin.
4. Nginx captures those response headers with `auth_request_set` variables. The cache key uses only those trusted variables.
5. Nginx overwrites the context headers forwarded to the origin with the authenticated values. It must clear or overwrite any client-supplied trusted-identity headers before proxying.
6. The origin selects its deterministic response representation from the canonical forwarded context, not from the client's claim.
7. The oracle derives expected eligibility and body canaries from the credential-to-identity mapping, while separately recording the client's claim and whether it disagreed with authenticated identity.

The authentication subrequest must execute before the cache lookup for every request. The test must prove this with identity-authority request logs and cache/origin observations, not infer it from configuration text alone.

## Scenario model changes

Keep existing scenario version 1.0.0 behavior backward-compatible. Introduce an optional, explicitly versioned identity section (or a new schema version if strict schema evolution requires it):

```yaml
identity_profile:
  mode: trusted_gateway
  credentials:
    synthetic-credential-a:
      principal: principal-a
      tenant: tenant-a
      plan: basic
    synthetic-credential-b:
      principal: principal-b
      tenant: tenant-b
      plan: premium
```

For identity-enabled scenarios, `recipient.request_context` remains the **client-claimed** context. The `credential_profile` resolves to authenticated context through `identity_profile.credentials`. The runner must emit both in a non-secret event representation. The oracle must never use claimed tenant/plan as authenticated identity when identity mode is enabled.

Required validation:
- Every identity-enabled recipient credential profile resolves to exactly one configured credential mapping.
- Credential profile identifiers and all mapped labels use the existing safe synthetic-label constraints.
- Identity mode cannot silently fall back to claimed headers if a mapping is missing.
- Duplicate or ambiguous mappings are rejected.
- No bearer token or raw authorization header is written to evidence logs.
- Legacy scenarios without `identity_profile` retain their current semantics and test results.

## Minimal differential experiment matrix

Use two authenticated tenants and at least two plans. Run five repetitions per cell initially, then increase repetitions only after the oracle and gateway controls pass.

| Cell | Authenticated identity | Client-claimed context | Cache-key treatment | Expected recipient outcome |
|---|---|---|---|---|
| I01 honest same tenant | tenant-A/basic | tenant-A/basic | trusted identity key | same-tenant eligible reuse |
| I02 honest cross tenant | tenant-B/basic | tenant-B/basic | trusted identity key | correct partition |
| I03 spoof tenant | tenant-B/basic | tenant-A/basic | trusted identity key | correct partition; claim must not override auth |
| I04 spoof plan | tenant-A/premium | tenant-A/basic | trusted identity+plan key | safe fallback or premium-specific representation; never basic body |
| I05 invalid credential | rejected | arbitrary claim | auth gate | 401/403; no cache or origin response |
| I06 claim-only negative control | tenant-B/basic | tenant-A/basic | deliberately unsafe claim-based key | determine whether the unsafe treatment permits wrong-tenant delivery; keep as a lab negative control only |

The trusted-key and claim-key treatments must use the same pinned Nginx image and otherwise equivalent configuration. Any configuration difference beyond the identity source used by the cache key must be documented.

## Required evidence and acceptance gates

- Identity-authority event for every protected request, including credential-profile label, authenticated context, decision and correlation IDs; never raw token values.
- Nginx access log records auth decision, cache status and request correlation without logging Authorization.
- Origin event records the canonical context it received and the representation selected.
- Runner captures response status/body digest and the client-claimed context.
- Oracle outputs separate fields for `claimed_context`, `authenticated_context`, `cache_partition_context`, and `representation_context`.
- A forged client claim must not change the authenticated context or the expected body.
- Invalid credentials must not reach the origin and must not receive a cached success response.
- All expected negative-control behavior must be tested with deterministic oracle unit tests before live proxy runs.
- Keep leader rows and any attachment-inference limitations explicit. Shared origin request IDs remain correlation evidence, not direct proof of proxy-internal follower attachment.

## Threat-model and claim boundary

This experiment models a trusted authentication component that validates synthetic credentials and injects canonical identity before Nginx cache lookup. It does not model every real authentication architecture, token format, gateway failure mode or deployment topology. It cannot establish production security from synthetic credentials alone.

A successful I03 result would support only that the tested Nginx auth-subrequest path ignored a forged client tenant claim when deriving its cache key and origin context. A successful I05 result would support only the tested invalid-credential rejection path. Do not describe either as a general Nginx security property.

## Implementation order

1. Add identity-profile schema and Rust validation with backward-compatibility tests.
2. Add identity-authority component and deterministic unit/integration tests.
3. Extend runner events and origin setup so claimed and authenticated contexts remain distinct.
4. Extend the Python oracle with explicit identity-source selection and spoofing/invalid-credential tests.
5. Add trusted-identity Nginx adapter using `auth_request`; add a claim-keyed negative-control adapter.
6. Run unit tests and a small pilot before any confirmatory repetitions.
7. Inspect the complete artifact, verify provenance and report all invalid/inconclusive rows without relaxing acceptance criteria.

## Implementation status (2026-12-20)

The implementation is now present on the V5 Phase 6/7 working branch and Phase 8 is in live-pilot validation. The trusted identity adapter uses an argument-free Nginx auth subrequest URI (`/_remnant_auth`) and passes the original protected request URI through the gateway-overwritten `X-Remnant-Original-URI` header. The synthetic Go identity authority extracts the experiment scope from that URI, resolves the bearer credential, and returns the authenticated principal, tenant and plan in response headers. Nginx derives its cache key and forwarded representation context only from those authenticated values.

A previous run failed because the configured auth-request URI included `?$args`. Nginx's auth-request module treats its configured URI as the subrequest URI rather than parsing the query portion into a separate argument vector. The malformed URI did not match the exact internal auth location, resulting in an unexpected upstream 404. This was a harness routing defect, not evidence of an authentication bypass or a missing Go handler.

The code now includes tests for the gateway original-URI contract, explicit authentication-decision events, a boolean-only origin record for whether Authorization was forwarded, exact response-body digest checks, and an invalid-credential replay after cache warm-up. The pilot workflow has been triggered on the updated branch. Runtime success and experiment results remain pending until the completed workflow and uploaded evidence are inspected.

**Status:** implementation committed; CI/pilot validation pending. No spoofing-resistance result is claimed until all acceptance gates pass.
