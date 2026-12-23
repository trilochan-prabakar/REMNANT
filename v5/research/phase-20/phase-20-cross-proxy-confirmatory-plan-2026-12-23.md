# REMNANT V5 — Phase 20: Cross-Proxy Confirmatory Validation

**Status:** Complete — 180/180 trials and 540/540 valid recipient rows across six cells; see [execution and evidence audit](phase-20-execution-and-evidence-audit-2026-12-23.md).  
**Parent:** Phase 19 heterogeneous Trickster PCF registration confirmation is complete.

## 1. Research question

Do recipient-level E10 outcomes reproduce in a larger, frozen campaign for Apache Traffic Server 10.2.1 and Trickster Progressive 2.2.0, under their tested native configurations and supported response-phase schedules?

This phase extends cross-proxy evidence; it does not claim that proxies implement equivalent internal mechanisms or that T1/T2 represent identical internal states.

## 2. Scope and comparison anchors

New execution is limited to:
- **Apache Traffic Server 10.2.1:** read-while-writer configuration; mixed and all-ineligible E10 cohorts at T1 and T2.
- **Trickster Progressive 2.2.0:** progressive collapsed-forwarding configuration; mixed and all-ineligible E10 cohorts at T2.

Previously audited results remain separate anchors, not pooled into Phase 20: NGINX and Squid T0 controls; Trickster Basic/Progressive T0 controls; Varnish T1 baseline versus tenant-keyed controls; Phase 7 ATS/Trickster pilots; Phase 19 direct Trickster PCF AddClient evidence; and Phase 18 direct-origin/Varnish route controls.

The full E01–E10 × proxy × phase matrix remains incomplete.

## 3. Frozen scenario matrix

Four 30-repetition scenario copies are frozen under `scenarios/`:

| Proxy | Cohort | Phase | Expected follower outcomes | Repetitions |
|---|---|---|---|---:|
| ATS 10.2.1 | Mixed | T1 | same-tenant `correct_fallback`; cross-tenant `correct_partition` | 30 |
| ATS 10.2.1 | All-ineligible | T1 | both cross-tenant followers `correct_partition` | 30 |
| ATS 10.2.1 | Mixed | T2 | same-tenant `correct_fallback`; cross-tenant `correct_partition` | 30 |
| ATS 10.2.1 | All-ineligible | T2 | both cross-tenant followers `correct_partition` | 30 |
| Trickster Progressive 2.2.0 | Mixed | T2 | same-tenant `correct_reuse`; cross-tenant `correct_partition` | 30 |
| Trickster Progressive 2.2.0 | All-ineligible | T2 | both cross-tenant followers `correct_partition` | 30 |

Each trial has one leader and two followers. Leaders remain baseline/inconclusive unless the deterministic oracle reports otherwise. The new campaign target is 180 trials and 540 recipient rows if all six cells complete; this is a target, not a result.

The scenario files are frozen copies of Phase 7/19 fixtures with only scenario identity, repetition count and seed changed. Tenant-specific chunk bodies, headers, recipient roles, phase barriers and timeouts are retained.

## 4. Execution and provenance

- Run one proxy at a time with fresh Compose state and the existing provenance-first launcher.
- Pin ATS to `trafficserver/trafficserver:10.2.1@sha256:f39a4bce59984fe97a916e99ec15ddfa8c22cdaa7c5843aeff37526ef5d24220`.
- Pin Trickster to upstream v2.2.0 and record its immutable image digest and source revision.
- Capture effective configuration hashes, image metadata, scenario hashes, seeds, all runner/origin JSONL, recipient results, analysis reports, Compose logs and execution manifests.
- No native attachment claim is made for ATS. Trickster direct AddClient evidence remains the Phase 19 instrumented result; Phase 20 uses the uninstrumented upstream image for recipient-outcome replication.
- Do not change adapter treatment, cache key, response policy or acceptance criteria after campaign start.

## 5. Acceptance gates

A cell is confirmatory only if:
1. All 30 scheduled trials have complete runner and origin evidence and runner exit code 0.
2. The analysis report contains exactly 90 valid recipient rows.
3. Each repetition contains the declared recipient set and T1/T2 phase.
4. Every follower matches its predeclared expected outcome in every valid trial.
5. Every recipient has a complete HTTP 200 response, non-empty body and body SHA-256 equal to the scenario-defined expected digest.
6. Scenario, proxy image and effective configuration provenance are present.
7. The independent verifier recomputes outcome counts from the report and raw files.
8. Incomplete, timed-out, invalid or unsupported attempts remain in artifacts and are not counted as valid trials.

If a cell fails these gates, report actual valid/incomplete counts and preserve it as partial. Do not rerun until green by silently changing scenario, timeout, image or oracle. A corrective attempt needs a documented reason and a separately identified execution.

## 6. Statistical and interpretation rules

- The trial/cohort is the unit of analysis; follower rows within one trial are correlated.
- Report per-cell planned, valid and incomplete trials, exact follower outcome counts and Wilson intervals for trial-level binary events where meaningful.
- Keep ATS and Trickster phase strata separate. T1/T2 are client-observable barriers, not universal internal states.
- Compare against previously audited NGINX/Squid/Trickster/Varnish evidence without pooling unlike phases or configurations.
- This is confirmatory for the six frozen cells only, not a universal estimate.

## 7. Claim boundaries

Permitted: reproducibility of recipient-level outcomes for the pinned ATS and Trickster configurations and six frozen cells, if gates pass.

Prohibited: universal proxy security/safety claims; equivalent-internal-mechanism claims; inferring attachment from origin counts or response similarity; treating ATS cache metrics as direct attachment; equating Trickster AddClient registration with complete delivery; generalizing to other versions, configs, phases or production traffic.

## 8. Execution files

- Scenarios: `scenarios/`
- Workflow: `../../../.github/workflows/v5-phase20-cross-proxy-confirmatory.yml`
- Independent verifier: `verify_cross_proxy.py`
- Tests: `tests/test_verify_cross_proxy.py`
- Final execution audit: `phase-20-execution-and-evidence-audit-2026-12-23.md`.

Phase 20 closes only after workflow and artifact reconciliation. Phase 21 is the final evidence/claim audit; Phase 22 is manuscript finalization, release preparation and closure. No Phase 23 is planned.
