# REMNANT V4 Research — Research Specification

## Candidate title
**Phase-Controlled Differential Testing of Per-Recipient Eligibility in HTTP Request Coalescing**  
Subtitle: A Multi-Proxy Experimental Evaluation of Correctness, Isolation and Performance.

## Research question
How do different HTTP proxy implementations handle heterogeneous per-recipient response eligibility when concurrent requests arrive at different stages of an in-flight upstream operation, and do their response paths preserve representation and isolation correctness?

## Research questions
- **RQ1:** Can implementations distinguish eligible/ineligible recipients within one concurrent cohort?
- **RQ2:** Does follower arrival phase affect whether a recipient waits, reuses, partitions, validates or independently forwards?
- **RQ3:** Do proxy architectures produce different recipient-level outcomes under equivalent controlled scenarios?
- **RQ4:** Can omission of a representation-affecting request attribute from a cache key create cross-recipient contamination?

## Hypotheses
- **H1:** Heterogeneous eligibility can produce different response paths within one logical cohort.
- **H2:** Arrival phase can influence the recipient's eventual response path.
- **H3:** Different implementations may produce materially different recipient-level outcomes.
- **H4:** Omitting a response-affecting key attribute can produce contamination where no other mechanism partitions or validates the representation.

These are hypotheses, not findings.

## Scope
In scope: controlled concurrent GET/HEAD cohorts, cold-miss and selected revalidation paths, heterogeneous identity/context, response directives, representation selection, T0/T1/T2 where supported, recipient response/header/provenance/completion checks, cross-proxy evaluation, controlled faults and performance measurements.

Out of scope: a new HTTP caching protocol, unrestricted internet scanning, universal safety claims, a universal proxy-internal event model, production customer traffic, treating one origin request as proof all followers attached, or treating AI as ground truth.

## Formal model
A scenario is `S = (O,P,C,A,G,Q,F,R)`: origin response; proxy/version/configuration; logical cohort; request attributes/identity; phase gates; protocol/application policy; fault profile; repetitions/randomization.

A logical cohort is not a proven internal proxy flight. Attachment state is `proven`, `corroborated`, `inferred`, `not_observed` or `not_applicable`.

**Admission eligibility** is whether a request may join/wait on a pending operation. **Response-reuse eligibility** is whether the origin response may be used for a recipient, considering HTTP rules, representation selection and declared application policy.

`reuse_permitted(i,r) = protocol_permitted(i,r) AND representation_compatible(i,r) AND application_policy_permitted(i,r)`

This is the research oracle decomposition, not a replacement for the complete RFC.

## Standards baseline
Use RFC 9111 and RFC 9110:
- `no-store`: a cache MUST NOT store the response and MUST NOT use it to satisfy another request.
- Unqualified `private`: a shared cache MUST NOT store the response.
- `no-cache`: reuse requires successful validation; not equivalent to `no-store`.
- `Vary`: a stored response cannot satisfy a later request without validation unless nominated request fields match.
- `Authorization`: shared-cache reuse is constrained by RFC 9111 §3.5; applicable explicit response permissions include `public`, `s-maxage` and `must-revalidate`, subject to requirements.
- `Set-Cookie` is a proxy/configuration test dimension, not a universal HTTP caching prohibition.
- Tenant identity/application policy are experiment inputs, not universal HTTP cache directives.

Test private and no-store separately. Private restricts shared-cache storage; no-store additionally prohibits use to satisfy another request.

Standards: https://www.rfc-editor.org/rfc/rfc9111.html and https://www.rfc-editor.org/rfc/rfc9110.html

## Correctness oracle
Evaluate each recipient independently:
1. Eligibility under protocol/application policy.
2. Representation: status, expected variant, byte length and SHA-256.
3. Relevant headers using explicit allowlists/normalization.
4. Provenance using synthetic origin IDs, canaries and correlated events.
5. Completion using length/stream termination/digest; identify truncation, abort and timeout.

Recipient outcomes: `correct_reuse`, `correct_fallback`, `correct_partition`, `correct_validation`, `representation_mismatch`, `unauthorized_reuse`, `header_mismatch`, `incomplete_response`, `timeout_or_hang`, `inconclusive`.

Trial validity is separate: `valid`, `invalid_trial`, `configuration_error`, `origin_error`, `unsupported_phase`, `not_attached`, `attachment_unverified`. Unsupported phase is not proxy failure; unproven attachment cannot support a confirmed follower-attachment defect.

## Evidence grades
- **A — Direct:** internal instrumentation/stable correlated native event identifies attachment.
- **B — Corroborated:** multiple independent observations support attachment without exposing join directly.
- **C — Inferred:** timing/counts/response similarity suggest but do not establish attachment.
- **U — Unobserved:** no meaningful evidence.

Grades describe evidence strength, not probability. Only A supports an unqualified direct-attachment claim.

## Phases and measurements
T0: leader reaches origin, headers held, followers launched.  
T1: leader headers observed by client, body held, followers launched.  
T2: first body chunk observed, later chunks held, followers launched.

Correctness: outcome rates, mismatches, unauthorized reuse, incomplete/timeout and evidence grades. Coordination: origin fetch count, overlap, wait duration, independent fallback and response timing. Performance: TTFB, completion latency, throughput, origin request reduction, CPU/RSS. Fewer origin requests is not a correctness success if an ineligible recipient receives the wrong response.

## Claim boundaries
Claim only exact tested scenarios, versions/configurations, observations, evidence grades and demonstrated reproducibility. Do not claim absolute novelty, universal safety/insecurity, attachment from near-simultaneous sends alone, a new vulnerability without independent validation, or general detection accuracy from a small synthetic dataset.
