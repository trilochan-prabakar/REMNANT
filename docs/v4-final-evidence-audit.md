# REMNANT V4 / PRISM-Cache — Experimental Evidence Audit

**Audit date:** 7 December 2026  
**Reviewed source:** V4 candidate workflow run `47837166955` and repository-stored WSL2 reproduction artifacts  
**Review type:** Internal evidence and provenance check; not independent replication.

## Executive result

The stored cumulative synthetic artifact contains exactly 150 records: 30 each for A, B, C, D and E, with all 150 marked valid. The two-record reference evaluation contains one synthetic unsafe fault and one synthetic safe control. The real-proxy matrix ZIP downloaded from GitHub Actions matches the recorded ZIP SHA-256. Its extracted JSON was independently hashed during this audit.

These results are internally consistent with the project's narrow claims, provided the limits below remain explicit. They do not establish broad real-world detection accuracy or proxy safety.

## 1. Cumulative A–E synthetic artifact

Repository artifact: `artifacts/independent-reproduction/v4-cumulative-ablation.json`.

- Record count: 150.
- A: 30 attempted, 30 valid, 0 invalid; classifications redacted.
- B: 30 attempted, 30 valid, 0 invalid; classifications redacted.
- C: 30 attempted, 30 valid, 0 invalid; classifications redacted.
- D: 30 attempted, 30 valid, 0 invalid; classifications redacted.
- E: 30 attempted, 30 valid, 0 invalid; 30 UNSAFE classifications.
- E oracle summary: TP=30, FN=0, inconclusive-positive=0, invalid=0, recall=1.0, decisive coverage=1.0; Wilson 95% interval for recall and decisive coverage approximately [0.8865, 1.0].

**Interpretation:** The experiment confirms repeated execution of the predeclared synthetic resource-only shared-flight fault and consistent E-condition detection in that harness/environment. A–D are evidence-availability conditions, not accuracy comparisons. E's 30/30 is conditional on one controlled injected fault, not a general detector accuracy estimate. Repeated trials share an environment and may not be statistically independent.

## 2. Labeled reference evaluation

Repository artifact: `artifacts/independent-reproduction/v4-reference-evaluation-report.json`.

- Total records: 2.
- One synthetic fault-injection case, labeled unsafe and classified unsafe.
- One synthetic negative-control case, labeled safe and classified safe.

**Interpretation:** This is a loader/metrics contract smoke check. Perfect two-record point estimates are not a statistically meaningful performance sample and must not be advertised as broad validation.

## 3. Real-proxy matrix artifact

GitHub Actions source: V4 workflow run [47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955).  
Artifact: `prism-cache-v4-real-proxy-matrix`, ID `16067433588`.  
Downloaded ZIP SHA-256: `4fd4870759b7e4d52cc7a778ba29210f5c3fe8d41949525bf3c99d6caeed31bd` — matches the release-package record.  
Extracted `v4-proxy-matrix.json`: 452,818 bytes; SHA-256 `68bff86800273ef02e21819547050a2a746f0f69e2ce2781341abb559edc9307`.

The artifact records five trials per target and a 0.25-second overlap opportunity window. The official release-target observations are:

| Target | Trials | SAFE | UNSAFE | INCONCLUSIVE | Interpretation |
|---|---:|---:|---:|---:|---|
| Squid 7.8 | 5 | 5 | 0 | 0 | Each tested recipient had an origin-correlated response for its expected principal |
| Skipper v0.28.36 (vulnerable release) | 5 | 0 | 0 | 5 | Black-box disclosure was not demonstrated; inconclusive is not safe |
| Skipper v0.28.37 (patched release) | 5 | 5 | 0 | 0 | Each tested recipient had an origin-correlated response for its expected principal |
| Trickster 2.2.0 | 5 | 5 | 0 | 0 | Each tested recipient had an origin-correlated response for its expected principal |

The separate upstream Skipper regression is distinct: the known regression test reproduces on v0.28.36 and passes on v0.28.37. It does not convert the official v0.28.36 black-box observations into UNSAFE findings.

### Additional diagnostic/experimental entries in the same artifact

- `skipper-diagnostic-v0.28.37`: five SAFE diagnostic-build trials. This is not an official unmodified release target.
- `skipper-loopback-experiment-v0.28.37`: five INCONCLUSIVE trials; 15 recipient observations were invalid due response-collection errors. It is not part of the official release-target matrix.
- `skipper-direct-backend-experiment-v0.28.37`: recorded in `target_errors` after a diagnostic metric timeout; the log also reports a support-listener port collision. This experiment did not complete and must not be presented as a successful result.

These experimental entries are preserved as failures/inconclusive evidence rather than silently promoted into official target outcomes.

## 4. Provenance and artifact handling

- The real-proxy ZIP SHA-256 was recomputed from the downloaded GitHub artifact and matched the release-package record.
- The extracted JSON SHA-256 was computed directly from the downloaded ZIP contents and recorded above.
- The A–E repository artifact contains 150 records and the expected 30-per-condition distribution.
- The WSL2 reproduction manifest lists SHA-256 checksums for its commit, environment, system, cumulative A–E JSON and reference report. This audit inspected the manifest and files' recorded contents; it did not independently rerun the WSL2 experiment.
- The WSL2 source commit is `835146a061d7e5635cdb9d289916070ce261191f`, not the final merge commit. The reproduction is maintainer-operated, not an independent second-operator reproduction.

## 5. Security observations from the real-proxy artifact

The inspected JSON stores response-body byte counts, completion flags and SHA-256 digests, plus canary SHA-256 values; it does not store the raw recipient response bodies or raw canary strings in the inspected recipient records. It also stores diagnostic metrics/routes payloads under Skipper diagnostic entries; these are not the recipient response bodies. A targeted scan of the artifact found no obvious bearer/basic credential or session-token strings. This is a bounded artifact inspection, not a comprehensive secret scanner.

## 6. Scientific limitations

- The real-proxy campaign is exploratory at five trials per target, below the project's stated 10-trial preliminary-stability and 30-trial important-finding targets.
- The 250 ms overlap opportunity for uninstrumented proxies does not prove every request joined the same in-flight operation.
- The matrix uses static per-principal Authorization values; it does not test real-proxy authentication-state transitions.
- The adapters observe client-side response completion and origin correlation; they do not expose internal follower admission, response-header/body-streaming, stale-revalidation or background-refresh phases where unsupported.
- Trickster progressive streaming was not enabled/tested in the current matrix.
- The black-box Skipper v0.28.36 results remain INCONCLUSIVE despite the separate upstream vulnerability regression.
- Synthetic and real-proxy observations must remain separate. No universal proxy safety or detection-accuracy claim is supported.



## Post-merge main-branch confirmation

The final V4 workflow ran on merge commit `c6d8e83c9290d593a379963f6560e75f550891f2` and passed all nine jobs: full V1/V2/V3/V4 regression, clean-checkout reproduction, A–E evaluation, public demo, wheel/CLI smoke, pip-audit, both Skipper upstream regressions, and the real-proxy matrix.

- Workflow: [47876712712](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47876712712)
- Main-branch real-proxy artifact ID: `16084534982`
- Artifact ZIP SHA-256 (recomputed after download): `246b97ea48fcc2dcedbd4c39e07f7c6c9a7c150db61062848709b2e5bcb36bee`
- Extracted JSON size: 452,803 bytes
- Extracted JSON SHA-256: `e0d5d54b204e1122bc82aa31fc7a9009b4365c58d502f95d3485a15c10efc5c4`

The main-branch artifact independently reproduced the documented official outcomes: Squid 7.8 5/5 SAFE; Skipper v0.28.36 5/5 INCONCLUSIVE; Skipper v0.28.37 5/5 SAFE; Trickster 2.2.0 5/5 SAFE. The diagnostic Skipper build recorded 5/5 SAFE. The loopback experiment remained 5/5 INCONCLUSIVE. The direct-backend experiment remained a recorded target error because the support-listener port collided and its diagnostic metric did not reach the expected threshold; it is not treated as a successful result.

The post-merge Nginx proxy_cache workflow `47876713270` and Varnish 7.6 workflow `47876712876` both passed. These runs validate the merged source and do not expand the documented five-trial or lifecycle-coverage claims.

## Conclusion

The available evidence supports the bounded claims in the V4 manuscript: a controlled synthetic methodology with a successful 150-trial A–E execution, a two-record reference smoke check, and exploratory observations on selected pinned real-proxy releases. The evidence does not support broader accuracy, exhaustive lifecycle coverage, or universal safety conclusions. Independent second-operator reproduction remains outstanding.
