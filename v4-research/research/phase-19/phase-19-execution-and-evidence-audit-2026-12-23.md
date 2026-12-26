# REMNANT V4 Research — Phase 19 Execution and Evidence Audit

**Date:** 2026-12-23  
**Status:** Complete — final workflow passed and artifact independently inspected  
**Research question:** In heterogeneous Trickster Progressive T2 cohorts, which recipients register with the leader's native PCF flight before later origin chunks are released, and do their complete recipient outcomes remain correct?

## 1. Execution provenance

- Workflow: [Phase 19 heterogeneous PCF run #51153462064](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51153462064)
- Workflow conclusion: success; all 15 job steps completed successfully.
- Source revision: `5ad298ce3516e6a8b02eff8c9a881b3c8144f6f2`
- Artifact ID: `17588795338`
- Artifact name: `remnant-v4-research-phase19-heterogeneous-trickster-pcf`
- ZIP size: 145,743 bytes
- Independently computed ZIP SHA-256: `867c663e96572791b09a711401bbb90caa4b7e6794149fdbe40a3182bd348677`

The artifact was downloaded from the completed workflow and extracted for independent review. Both instrumented and uninstrumented cohorts contain five trial runner logs, five origin logs, recipient results, analysis reports, scenario snapshots and execution manifests. Every schedule reports runner exit code 0.

## 2. Pinned source, image and configuration provenance

- Trickster upstream tag: `v2.2.0`
- Trickster source commit: `7788e6dbacb461b8da009ed3d403286024c9a4cc`
- Instrumented local image: `sha256:635bad3e56ad921f53506fcc6bc3f5e4d468098443bc4d6fc5cda860e6a32c1f`
- Uninstrumented upstream image: `ghcr.io/trickstercache/trickster:2.2.0`, digest `sha256:5ff59f5167e5ca1240d75f8c1973af277b1d950cdad415bffe271ce5947c4746`
- Instrumented Compose SHA-256: `67a6ed8034cbd94133201dd020cef7365b693501c1ce4e75a65f1b1ec827a21d`
- Progressive config SHA-256: `be13a12e7312f6c6595f4bc8e3db855c29225b7823bd115ddb8ec15596c6175f`
- Mixed scenario SHA-256: `bb20c0b91e9cbbf76322910b26083430c98339fdfb51197134f1e109e1e4fe5f`
- All-ineligible scenario SHA-256: `35a583d173376936efe8a68f57f832bd48752dd4f0ee0879915364e7e97f4cfd`
- Instrumentation provenance records `behavior_change_intended=false`; this is design intent, not proof of zero runtime overhead.

The instrumented image is a locally built content-addressed image. Its local image digest is recorded; no claim is made that it is a published upstream registry image.

## 3. Schedule and recipient validity

Two cohorts were executed independently:

| Cohort | Arm | Trials | Recipient rows | Valid rows | Runner exit |
|---|---|---:|---:|---:|---:|
| Mixed eligibility | Instrumented | 5 | 15 | 15 | 0 |
| Mixed eligibility | Uninstrumented | 5 | 15 | 15 | 0 |
| All-ineligible | Instrumented | 5 | 15 | 15 | 0 |
| All-ineligible | Uninstrumented | 5 | 15 | 15 | 0 |
| **Total** | | **20** | **60** | **60** | |

The instrumented and uninstrumented arms were executed sequentially with matching scenario seeds within each cohort (mixed 72121; all-ineligible 72122). This is a descriptive control, not a randomized paired experiment. The two cohorts and the two arms remain separately reported.

## 4. Recipient outcomes

### Mixed eligibility

| Recipient role | Expected outcome | Instrumented result | Native registration relative to leader flight |
|---|---|---:|---|
| Leader | Baseline/inconclusive | 5/5 inconclusive | Leader registration observed |
| Same-tenant eligible follower | `correct_reuse` | 5/5 correct | Registered with leader's flight in 5/5 |
| Cross-tenant ineligible follower | `correct_partition` | 5/5 correct | No registration with leader's flight in 5/5 |

### All-ineligible

| Recipient role | Expected outcome | Instrumented result | Native registration relative to leader flight |
|---|---|---:|---|
| Leader | Baseline/inconclusive | 5/5 inconclusive | Leader registration observed |
| Tenant-B cross-tenant follower | `correct_partition` | 5/5 correct | No registration with leader's flight in 5/5 |
| Tenant-C cross-tenant follower | `correct_partition` | 5/5 correct | No registration with leader's flight in 5/5 |

Across the two instrumented cohorts, all 30 recipient rows were valid. There were 5 eligible same-tenant follower rows with correct reuse and 15 ineligible cross-tenant follower rows with correct partitioning; the ten leader rows remain inconclusive baseline rows.

## 5. Native PCF call-site evidence

The instrumented proxy log contained:

| Event | Count |
|---|---:|
| `pcf_candidate_evaluated` | 26 |
| `pcf_client_registered` | 30 |
| `pcf_session_created` | 25 |
| `pcf_session_copy_finished` | 25 |
| `pcf_session_not_created` | 1 |

The verifier independently correlated recipient request IDs, recipient IDs, experiment IDs and hashed flight identifiers. It counted 20 direct follower-request registration events across the two cohorts (10 per cohort), in addition to leader registrations. Five mixed-cohort eligible followers matched the leader's flight hash. The 15 ineligible followers did not match the leader's flight hash; each was correlated to its own independent origin response and separate PCF flight.

All recorded registration events occurred after the corresponding runner dispatch and before the first origin later-chunk gate release. The runner also confirmed the client-observed T2 first-body-chunk barrier before follower dispatch, and follower response headers were observed before later chunks were released.

This is grade-A evidence of invocation of the named `ProgressiveCollapseForwarder.AddClient` call site and registration with the observed flight in these captured runs. It does not prove that a registered client received every byte or that the complete stream was delivered. Non-registration with the leader flight does not independently identify the internal policy/refusal reason.

## 6. Instrumented/uninstrumented equivalence

The two equivalence reports each compared 15 recipient rows. Across all 30 comparisons, the following fields matched:

- recipient outcome;
- completion state;
- HTTP status code;
- response-body SHA-256;
- response-body byte count.

Both cohort equivalence reports returned `equivalent=true`. Every row was a complete HTTP 200 response with a non-empty body and a digest matching its scenario-defined expected representation.

The arms were sequential and small. The result supports descriptive functional equivalence for the recorded fields, not zero instrumentation overhead, absence of all observer effects, or a performance conclusion.

## 7. Validation chronology and preserved failures

The final passing execution followed several preserved validation failures:

- An initial workflow validation stopped at a pre-existing repository-wide Rust formatting check before any experiment ran.
- A subsequent run completed the experiments but the verifier searched for artifact directories derived incorrectly from diagnostic fixture filenames. The artifact itself contained complete reports; independent inspection confirmed the path-mapping defect.
- The first regression test then exposed a second normalization defect: `Path.stem` retained the `.example` suffix. The helper was corrected to strip the full `.example.yaml` suffix before removing `-large-first-chunk`.
- The final commit `5ad298ce3516e6a8b02eff8c9a881b3c8144f6f2` passed the regression tests, the workflow verifier and both equivalence checks.

These failed attempts are not counted as Phase 19 experiment repetitions. They remain visible in GitHub Actions history.

## 8. Bounded conclusion

For Trickster v2.2.0, the pinned Progressive configuration and the two tested heterogeneous T2 schedules:

1. the same-tenant eligible follower registered with the leader's observed PCF flight in all five mixed-cohort trials and received the expected representation;
2. each cross-tenant ineligible follower was excluded from the leader's observed flight in all 15 instrumented follower observations and received its own expected representation;
3. the complete recipient outcome and body fields compared here were equivalent between the instrumented and uninstrumented five-trial arms.

The experiment does not establish universal Trickster behavior, behavior for other versions or configurations, equivalence at untested phases, a production security guarantee, or complete downstream delivery from AddClient registration.

## 9. Reproduction and retained evidence

- [Frozen Phase 19 protocol](phase-19-heterogeneous-trickster-pcf-registration-plan-2026-12-23.md)
- [Workflow](../../../.github/workflows/v5-phase19-heterogeneous-pcf.yml)
- [Instrumented verifier](../../adapters/trickster-instrumented/verify_heterogeneous_pcf.py)
- [Instrumented/uninstrumented comparator](../../adapters/trickster-instrumented/compare_heterogeneous_pcf.py)
- [Workflow run and retained artifact](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51153462064)

Phase 19 is closed. Phase 20 is reserved for claim-driven cross-proxy validation; Phases 21–22 are reserved for the final evidence/claim audit and manuscript/release preparation. No Phase 23 is planned.

PR #18 remains **open, draft and unmerged**.
