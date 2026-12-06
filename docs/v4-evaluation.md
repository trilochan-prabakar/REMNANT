# PRISM-Cache V4 — Evaluation Metrics and Reporting Rules

## Classification inputs

Every evaluation case must have:
- A ground-truth label indicating whether the controlled scenario should violate the declared principal-isolation policy.
- The oracle classification: SAFE, UNSAFE, or INCONCLUSIVE.
- A validity flag indicating whether the run completed with sufficient evidence to be included.

Ground truth comes from the controlled fault/negative-control configuration, not from the oracle output. Never derive ground truth from the classification being evaluated.

## Confusion matrix

| Ground truth | Oracle UNSAFE | Oracle SAFE | Oracle INCONCLUSIVE |
|---|---:|---:|---:|
| Unsafe fault | True positive (TP) | False negative (FN) | Inconclusive positive |
| Safe control | False positive (FP) | True negative (TN) | Inconclusive negative |

Invalid runs are excluded from the confusion matrix and counted separately. They must be reported with reasons; they must not be silently discarded.

## Metrics

- Precision = TP / (TP + FP).
- Recall / detection rate = TP / (TP + FN + inconclusive-positive).
- F1 = harmonic mean of precision and recall when both are defined.
- False-positive rate = FP / (FP + TN), computed over decisive negative controls.
- Overall decisive coverage = (TP + FP + TN + FN) / valid cases.
- Positive decisive coverage = (TP + FN) / all valid positive cases.
- Negative decisive coverage = (FP + TN) / all valid negative cases.

Inconclusive positive cases count as missed detections in recall. Inconclusive cases are not silently counted as SAFE. FPR is reported only over decisive negative controls and must always be accompanied by negative decisive coverage.

The current metrics module reports Wilson score 95% confidence intervals for recall and FPR. The recall denominator includes inconclusive positives. The FPR interval uses decisive negative controls only. Report both interval denominators.

## Repetition and stability

- Exploratory scenarios: at least 3 valid repetitions.
- Preliminary stability: at least 10 valid repetitions.
- Important final findings: target 30 valid repetitions where practical.
- Report all attempts, valid runs, invalid runs, and classifications.
- Report exact proxy version, image digest, configuration digest, and environment for real-proxy results.
- Do not combine runs from different proxy versions into one undifferentiated sample.

## Ablation design

Use identical targets, fault models, principal policies, and repetition schedules for each condition:

A. Uncontrolled/basic concurrent requests.
B. A + identity-dimension discovery.
C. B + deterministic phase scheduling.
D. C + authentication-state transitions.
E. Full per-recipient oracle and correlated evidence.

Report incremental changes in detection, coverage, repeatability, evidence completeness, and overhead. An ablation is meaningful only if the compared conditions differ in the named capability and not in unrelated experimental inputs.

## Interpretation constraints

- A cache HIT, one origin fetch, identical bodies, or a leader/follower count is not independently a security finding.
- A changed response fingerprint is evidence that the tested dimension affected the observed representation; it does not prove a cache/coalescing key.
- Unsupported phases are not counted as failed phases.
- Results from synthetic fault injection must be separated from defects in unmodified proxy releases.
- Proxy defects must be separated from unsafe origin/cache policy.
- A negative result applies only to the tested version, configuration, request dimensions, policy, phases, and repetitions.


## Labeled dataset format

Evaluation input is JSON Lines (one JSON object per case). Each record must include:
- `case_id`: unique record identifier.
- `scenario_id`: controlled scenario identifier.
- `ground_truth`: `unsafe` or `safe`, assigned from the controlled fault/negative-control design before examining the oracle output.
- `classification`: `unsafe`, `safe`, or `inconclusive`.
- `valid`: whether evidence is sufficient for inclusion; invalid records must include `invalid_reason`.
- `evidence_type`: for example `synthetic_fault_injection`, `synthetic_negative_control`, or `real_proxy`.
- `provenance`: exact test, run, artifact, or evidence reference supporting the record.
- `target`: optional proxy or harness identifier.

The loader rejects missing labels, duplicate case IDs, malformed classifications, and invalid records without a reason. It never derives ground truth from the oracle classification. Use `load_evaluation_dataset(path)` and `evaluate_records(records)` to connect the labeled records to the existing metrics implementation.

The initial `tests/fixtures/v4/reference-evaluation.jsonl` contains two deterministic synthetic reference cases sourced from the controlled-coalescer integration tests: one resource-only cross-principal replay fault (ground truth UNSAFE) and one principal-plus-resource isolation negative control (ground truth SAFE). This is a loader/metrics contract fixture, **not** a statistical evaluation sample and not evidence about any unmodified real proxy. Its perfect two-case metrics are only a smoke check; they must not be presented as measured detection performance. Real-proxy matrix observations remain exploratory and are not assigned ground-truth labels by version expectation alone. In particular, the Skipper 0.28.36 black-box INCONCLUSIVE observations are not relabeled UNSAFE merely because a separate upstream regression test establishes the release's known vulnerability.

Generate a machine-readable report with `python scripts/v4/evaluate_dataset.py --input tests/fixtures/v4/reference-evaluation.jsonl --output artifacts/v4-reference-evaluation-report.json`. The report includes overall metrics plus separate evidence-type and target strata, confusion counts, inconclusive/invalid counts, invalid reasons, coverage, and Wilson intervals. It is intentionally dataset-driven: it does not auto-label raw proxy matrix artifacts or infer expected truth from proxy version names.

Automated aggregation of real-proxy matrix artifacts into a version-stratified, ground-truth-labeled evaluation report remains pending. Synthetic fault-injection, synthetic negative controls, and unmodified proxy releases must remain separate strata.
\n## Current implementation status

The V4 metrics module implements confusion-matrix accounting, explicit inconclusive/invalid counts, coverage, precision, recall, F1, false-positive rate, and Wilson intervals. A JSONL labeled-dataset loader now validates explicit ground truth, unique case IDs, validity reasons, and provenance, and connects records to the metrics module. A two-case deterministic synthetic reference fixture exercises this contract; it is not a statistical evaluation sample. The real-proxy matrix records buffered response byte counts and SHA-256 digests, explicit client-side body-completion provenance, origin-request correlation status, and evidence-validity reasons. Failed body collection is not assigned a completion event or fabricated digest. The 6 December 2026 real-proxy artifact is documented in [the real-proxy research record](v4-proxy-research.md). It remains a trial-level exploratory matrix, not a ground-truth-labeled evaluation dataset; automated aggregation of real-proxy artifacts and a generated evaluation report remain pending. The current real-proxy sample is five trials per target, below the 10-run preliminary-stability and 30-run important-finding targets above.

## Controlled ground-truth scenario coverage

The controlled scenario regression suite in `tests/v4/test_ground_truth_scenarios.py` adds executable positive and negative controls around the synthetic runner:

- A resource-only shared flight returns Alice's principal-specific representation to an independently authorized Bob; the foreign canary is a positive UNSAFE finding even though both recipients are allowed to access the resource.
- Principal/resource partitioning keeps requests independent and preserves per-principal origin authorization.
- Expired and revoked credentials, failed authentication results, and a valid credential rotation are exercised at the coordinated pre-authorization phase.
- Missing response bodies and unrecognized representations remain INCONCLUSIVE rather than being treated as SAFE.

These are deterministic synthetic harness scenarios, not findings about unmodified proxy releases. The suite asserts origin-observation counts and recipient classifications alongside HTTP statuses so a status-only outcome cannot masquerade as isolation evidence. Existing tests separately cover delayed authentication, response-header leakage, and incomplete evidence handling. The two-record reference JSONL fixture remains a minimal loader/metrics contract fixture; it is not expanded into a performance sample by these regression additions.
