# REMNANT V4 Research — Phase 20 Execution and Evidence Audit

**Date:** 2026-12-23  
**Status:** Complete — workflow passed; downloaded artifact independently inspected.

## 1. Execution provenance

- Workflow: [Phase 20 run #51348132604](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51348132604)
- Conclusion: success; all job steps passed.
- Source revision: `eb7f3c68c62dc6b0b4de3ab2bcd999c33028c4ce`
- Artifact ID: `17668038810`; name: `remnant-v4-research-phase20-cross-proxy-confirmatory`
- ZIP size: 986,707 bytes
- ZIP SHA-256: `5a9ffdedb4227c5c826b771c7c03569508f6747dfb981096dd2514a443777802`

The artifact was downloaded and extracted. The independent audit recomputed outcomes from all recipient rows, checked every runner/origin JSONL pair and verified complete response bodies/digests rather than relying only on the workflow summary.

## 2. Frozen matrix and outcome counts

Each cell completed 30/30 repetitions. Each trial contained one leader and two followers.

| Proxy | Cohort | Phase | Trials | Recipient rows | Observed outcomes |
|---|---|---|---:|---:|---|
| ATS 10.2.1 | Mixed | T1 | 30/30 | 90/90 | 30 inconclusive leaders; 30 correct_fallback; 30 correct_partition |
| ATS 10.2.1 | All-ineligible | T1 | 30/30 | 90/90 | 30 inconclusive leaders; 60 correct_partition |
| ATS 10.2.1 | Mixed | T2 | 30/30 | 90/90 | 30 inconclusive leaders; 30 correct_fallback; 30 correct_partition |
| ATS 10.2.1 | All-ineligible | T2 | 30/30 | 90/90 | 30 inconclusive leaders; 60 correct_partition |
| Trickster Progressive 2.2.0 | Mixed | T2 | 30/30 | 90/90 | 30 inconclusive leaders; 30 correct_reuse; 30 correct_partition |
| Trickster Progressive 2.2.0 | All-ineligible | T2 | 30/30 | 90/90 | 30 inconclusive leaders; 60 correct_partition |
| **Total** | | | **180/180** | **540/540** | **30 correct_reuse; 60 correct_fallback; 270 correct_partition; 180 inconclusive leaders** |

There were zero invalid rows, timeouts, incomplete responses, representation mismatches, header mismatches or unauthorized-reuse outcomes.

## 3. Independent raw-evidence reconciliation

For every cell:
- Exactly 90 recipient rows were present and valid.
- All 30 repetitions had the expected recipient set and phase.
- All recipients had complete HTTP 200 responses, non-empty bodies and SHA-256 digests equal to the scenario-defined expected representation.
- All 30 runner JSONL files and all 30 origin JSONL files were present and non-empty.
- Runner and origin streams shared the same experiment ID within every trial.
- Schedule manifests reported runner exit code 0 and an analysis report.
- Provenance contained scenario hashes, image metadata and effective configuration-file hashes.

Across the artifact this is 180 runner JSONL files and 180 origin JSONL files. The independent raw-data checks were repeated after download; they did not rely solely on the workflow verifier output.

## 4. Proxy and configuration provenance

**Apache Traffic Server**
- Requested image and captured immutable RepoDigest: `trafficserver/trafficserver@sha256:f39a4bce59984fe97a916e99ec15ddfa8c22cdaa7c5843aeff37526ef5d24220`
- compose.yaml SHA-256: `2cfcba70c7ddd3e58cca34433133297f0bf41619a8211c6c5d22a66869bc1508`
- records.yaml SHA-256: `95cb5bc7e7fb803a969449d4998e222d3bfd55cc0bcde5bab4c015902bdc7743`
- remap.config SHA-256: `3308f0320c4fc6eab2bd0465ecf62022fb75b80ec469fd31d77adfd88f82afd5`
- logging.yaml SHA-256: `3420746bfd486baa28982b9dc52446422338c79754c1fb02de93e62a40d7ab36`

**Trickster Progressive**
- Requested image: `ghcr.io/trickstercache/trickster:2.2.0`
- Captured immutable RepoDigest: `ghcr.io/trickstercache/trickster@sha256:5ff59f5167e5ca1240d75f8c1973af277b1d950cdad415bffe271ce5947c4746`
- compose.yaml SHA-256: `91b773d04fe718783eecb18f5ae81cc5cd0e26a8ab7fbdc4ba7906bdcc31832a`
- trickster-progressive.yaml SHA-256: `be13a12e7312f6c6595f4bc8e3db855c29225b7823bd115ddb8ec15596c6175f`

Each provenance manifest records source revision `eb7f3c68c62dc6b0b4de3ab2bcd999c33028c4ce`, scenario SHA-256, proxy image metadata and configuration-file hashes.

## 5. Interpretation and limitations

The key difference is proxy-specific:
- ATS T1 and T2: the same-tenant follower used `correct_fallback` in 30/30 trials at each phase.
- Trickster Progressive T2: the same-tenant follower used `correct_reuse` in 30/30 trials.
- All cross-tenant ineligible followers used `correct_partition` in every tested cell.

This is a difference in recipient-level outcomes under the pinned configurations. It does not prove the internal reason for ATS fallback, direct ATS attachment or identical internal mechanisms. The ATS native cache log file in the artifact was empty; ATS attachment remains C/U and no native follower-registration claim is made. Trickster Phase 20 used the uninstrumented upstream image. The separate Phase 19 instrumented campaign directly observed AddClient registration, but that is not proof of complete stream delivery.

The trial-level composite outcome was correct in 30/30 trials per cell. Its descriptive 95% Wilson interval is approximately 88.6%–100% under a binomial model. Follower rows within a trial are correlated and are not treated as independent observations. Results are not pooled across proxy or phase strata.

ATS Compose logs contained startup/records-parsing notes. Trickster Compose logs contained four warnings about unused default listeners and disabled TLS listeners because no mapped backend provided a TLS certificate; no error-level lines were found. The separately captured ATS native cache log was empty.

Earlier Phase 20 workflow attempts stopped in static validation before proxy experiments. They produced no experiment rows and are not counted as repetitions. The final successful run above is the sole Phase 20 confirmatory execution reported here.

## 6. Bounded conclusion

For the exact pinned ATS 10.2.1 and Trickster Progressive 2.2.0 configurations, the six frozen E10 cells reproduced their predeclared recipient outcomes in 30/30 trials per cell. All 540 recipient rows were valid, complete HTTP 200 responses with scenario-expected body digests. ATS same-tenant followers correctly fell back; Trickster same-tenant followers correctly reused; cross-tenant ineligible followers partitioned in every tested cell.

This does not establish universal proxy behavior, production security guarantees, native ATS follower attachment, internal mechanism equivalence or complete delivery from Trickster AddClient registration. The full E01–E10 × proxy × phase matrix remains incomplete.

## 7. Reproduction and retained evidence

- [Frozen Phase 20 protocol](phase-20-cross-proxy-confirmatory-plan-2026-12-23.md)
- [Independent verifier](verify_cross_proxy.py)
- [Scenario fixtures](scenarios/)
- [Workflow](../../../.github/workflows/v5-phase20-cross-proxy-confirmatory.yml)
- [Workflow run and retained artifact](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51348132604)

Phase 20 is closed. Phase 21 is the final evidence/claim audit. Phase 22 is manuscript finalization, release preparation and repository-side closure. No Phase 23 is planned.

PR #18 remains **open, draft and unmerged**.
