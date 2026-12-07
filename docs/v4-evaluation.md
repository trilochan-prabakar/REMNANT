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

The metrics module reports Wilson score 95% confidence intervals for precision, recall, false-positive rate, and overall/positive/negative decisive coverage. Recall includes inconclusive positives; FPR uses decisive negative controls only. Interpret each interval with its denominator. F1 is a point estimate, not a binomial proportion.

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

Automated import of real-proxy matrix artifacts is provided as a separate, explicitly unlabeled observation stream. These observations are not merged into the ground-truth-labeled scoring dataset. Synthetic fault-injection, synthetic negative controls, and unmodified proxy releases remain separate strata.
\n## Current implementation status

The V4 metrics module implements confusion-matrix accounting, explicit inconclusive/invalid counts, coverage, precision, recall, F1, false-positive rate, and Wilson intervals. A JSONL labeled-dataset loader now validates explicit ground truth, unique case IDs, validity reasons, and provenance, and connects records to the metrics module. A two-case deterministic synthetic reference fixture exercises this contract; it is not a statistical evaluation sample. The real-proxy matrix records buffered response byte counts and SHA-256 digests, explicit client-side body-completion provenance, origin-request correlation status, and evidence-validity reasons. Failed body collection is not assigned a completion event or fabricated digest. The 6 December 2026 real-proxy artifact is documented in [the real-proxy research record](v4-proxy-research.md). A separate importer now converts official real-proxy matrix trials into normalized JSONL observations, and the dataset-driven evaluation CLI generates stratified statistical reports from explicitly labeled JSONL. The real-proxy observations remain an unlabeled observation stream (`ground_truth: null`); they are not accepted by the labeled scoring loader and cannot support precision, recall, F1, or FPR until defensible ground truth is added with independent provenance. The current real-proxy sample is five trials per target, below the 10-run preliminary-stability and 30-run important-finding targets above.

## Identity-dimension discovery evidence reports

The differential discovery engine can now serialize its results as a separate,
deterministic JSON evidence artifact using
`build_identity_discovery_report` or `render_identity_discovery_report` from
`remnant.v4.identity`. Each record preserves the tested dimension label and
location, baseline/variant status codes, and selected-header/body SHA-256
fingerprints. It does not serialize raw request values, credentials, response
headers, or response bodies.

The report explicitly sets `ground_truth: null` and
`cache_key_membership: "not_tested"`. A fingerprint difference means only
that the tested dimension affected the observed response representation under
that probe and environment. No observed difference means only that this probe
did not observe a difference. Neither outcome establishes cache-key membership,
cache partitioning, principal isolation, or a vulnerability. Cache-key behavior
requires separate controlled cache/coalescing experiments and correlated
per-recipient evidence. Discovery remains independent of
`SyntheticExperimentRunner` and does not modify coalescing policy.

## Executable cumulative A–E ablation

The cumulative five-condition experiment is implemented by
`scripts/v4/run_cumulative_ablation.py`. Run it with:

```bash
python scripts/v4/run_cumulative_ablation.py --repetitions 3 --output artifacts/v4-cumulative-ablation.json
```

Use `--repetitions 10` for preliminary stability and `--repetitions 30`
for important findings where practical. The script preserves each attempted
trial, validity flag, invalid reasons, origin observations, event counts, and
condition-specific evidence. The report includes a canonical design digest.

| Condition | Added capability | Evidence exposed |
|---|---|---|
| A | Basic uncontrolled concurrent requests | Response statuses, origin observations and event counts |
| B | A + identity-dimension discovery | A plus selected-header/body fingerprints from differential probes |
| C | B + deterministic phase scheduling | B plus controlled phase admission and release evidence |
| D | C + authentication-state transitions | C plus a revoked-credential transition before origin authorization |
| E | D + full per-recipient oracle and correlated evidence | D plus recipient classifications, canary/header results, request IDs and principal correlation |

Important implementation constraint: `SyntheticExperimentRunner` always
executes its per-recipient oracle as part of the harness validity contract.
Conditions A–D therefore redact the classification from their exported
records; they do not disable the oracle internally. Only E exports the full
oracle result and correlated per-recipient evidence. Consequently A–D measure
the staged availability and overhead of evidence, **not detector accuracy**.
Do not calculate A–D precision, recall, F1, or FPR. Condition E is the only
condition in this ablation with an exported classification suitable for
explicitly labeled scoring.

The B probe uses the independent differential-discovery engine. A changed
fingerprint identifies a response-affecting dimension; it does not prove
cache-key membership or partitioning. The C schedule is phased; A and B use
concurrent admission. D and E apply a Bob credential-revocation transition.
The controlled fault is a resource-only shared flight between Alice and Bob;
ground truth is assigned from that predeclared fault design, not from oracle
output.

This is a synthetic harness ablation, not a real-proxy benchmark and not a
causal estimate about unmodified Squid, Skipper, or Trickster releases. Repeated
trials in one process/environment may be dependent. Report all attempts,
invalid trials and outcomes, and keep synthetic and real-proxy evidence strata
separate. The 24-condition crossed authentication matrix described above
remains a separate complementary experiment, not a substitute for A–E.

## Controlled ground-truth scenario coverage

The controlled scenario regression suite in `tests/v4/test_ground_truth_scenarios.py` adds executable positive and negative controls around the synthetic runner:

- A resource-only shared flight returns Alice's principal-specific representation to an independently authorized Bob; the foreign canary is a positive UNSAFE finding even though both recipients are allowed to access the resource.
- Principal/resource partitioning keeps requests independent and preserves per-principal origin authorization.
- Expired and revoked credentials, failed authentication results, and a valid credential rotation are exercised at the coordinated pre-authorization phase.
- Missing response bodies and unrecognized representations remain INCONCLUSIVE rather than being treated as SAFE.

These are deterministic synthetic harness scenarios, not findings about unmodified proxy releases. The suite asserts origin-observation counts and recipient classifications alongside HTTP statuses so a status-only outcome cannot masquerade as isolation evidence. Existing tests separately cover delayed authentication, response-header leakage, and incomplete evidence handling. The two-record reference JSONL fixture remains a minimal loader/metrics contract fixture; it is not expanded into a performance sample by these regression additions.


## Real-proxy observation import

The real-proxy matrix importer converts only the four official release targets into normalized trial-level JSONL observations. It preserves each trial's observed SAFE/UNSAFE/INCONCLUSIVE classification, validity reasons, recipient-level body/correlation evidence, exact image identity, and artifact provenance. Diagnostic Skipper builds and experimental variants are intentionally excluded from this official-release observation stream.

Example:

```bash
python scripts/v4/import_proxy_matrix.py \
  --input artifacts/v4-proxy-matrix.json \
  --output artifacts/v4-real-proxy-observations.jsonl \
  --artifact-name prism-cache-v4-real-proxy-matrix \
  --artifact-id 16000368704 \
  --workflow-run-id 47680507341 \
  --artifact-sha256 23f2500649760331681c5751fbc6eedbf2249bed63411298afd98eb0e3121910
```

The importer calculates and records the matrix JSON SHA-256 itself. For the inspected CI artifact, the ZIP SHA-256 is `23f2500649760331681c5751fbc6eedbf2249bed63411298afd98eb0e3121910`, and the extracted `v4-proxy-matrix.json` SHA-256 is `529442c249a452fe9e1c4c88612876c200abe3b4b3f11990da6871d432accfb7`.

The normalized records deliberately carry `ground_truth: null` and `scoring_status: "unlabeled_observation"`. They are not accepted by the labeled-dataset scoring loader and must not be included in precision, recall, F1, or false-positive calculations. In particular, the five Skipper 0.28.36 black-box INCONCLUSIVE trials remain INCONCLUSIVE; the independent upstream regression test is separate evidence and does not relabel these matrix trials. A future evaluation may add a separate, explicitly justified ground-truth annotation layer with its own provenance, but the importer itself never infers one from proxy version or oracle classification.

Validity is calculated from trial-level invalid reasons and recipient-level evidence validity, body completeness, origin-request correlation, and unique request identifiers. Invalid observations remain in the output with their reasons; they are not silently discarded or converted to SAFE. The importer reports observation counts and classifications but no detection-performance metrics because no ground truth is assigned.


## Statistical evaluation and repetition analysis

Report schema version 2 adds Wilson 95% intervals for precision, recall, false-positive rate, and overall, positive, and negative decisive coverage. It also reports repeated-run stability grouped independently by scenario ID, target, and evidence type. Each group includes attempted, valid, and invalid runs; valid classification counts; modal-classification fraction; decisive-only repeatability; and achieved repetition milestones.

The milestones are 3 valid repetitions for exploratory coverage, 10 for preliminary stability, and 30 as a target for important findings where practical. Invalid attempts count toward attempted runs but are excluded from classification repeatability. INCONCLUSIVE remains in the all-valid classification distribution and is excluded only from the separate decisive-only repeatability fraction. Ties in the modal classification are resolved lexically for deterministic output.

Repeatability is descriptive, not correctness. Wilson intervals do not remove dependence between repeated trials. The real-proxy matrix remains five trials per target and does not meet the 10-run preliminary-stability target. Unlabeled real-proxy observations must never be pooled with labeled synthetic cases or used to calculate precision, recall, F1, or FPR. F1 remains a point estimate; a future interval requires an explicitly declared resampling design that respects the experimental unit.


## Authentication- and schedule-aware pairwise interaction evidence

The V4 identity package now exposes `PairwiseInteractionExperimentRunner` for running selected 2×2 identity-dimension pairs under isolated synthetic authentication and scheduling conditions. Each factorial cell receives a fresh authentication controller and event journal. The report preserves cell-level transition timing, authentication decision, response status, response fingerprints, event count, and phase-release status.

The `phased` condition gates each cell at a named two-participant admission barrier, applies configured state transitions after arrival, and then releases the probe. The `concurrent` condition applies transitions immediately before dispatch of each cell's probe; it does not mean that the four factorial cells are executed simultaneously. Revoked/expired credentials are represented by synthetic 403 responses and delayed authentication by synthetic 503 responses; in either case the supplied sender is not called.

This is a synthetic orchestration harness around an injected authorized-lab sender, not a real-proxy evaluation. The output remains descriptive: `ground_truth: null`, `cache_key_membership: not_tested`, and `security_classification: not_assessed`. It does not implement or replace the cumulative A–E ablation, and it does not establish cache-key membership, principal isolation, or a vulnerability.


## Executed cumulative A–E evaluation — 7 December 2026

The CI evaluation job executed the cumulative experiment with 30 repetitions
per condition (150 total trials) on Python 3.12. All 150 trials were valid:
30/30 in each of A, B, C, D, and E. No invalid trial was observed. The
differential identity probe was independently repeated for each B–E trial,
for 120 identity probes in total (two requests per probe).

| Condition | Attempts | Valid | Invalid | Mean event count | Mean origin observations | Exported classification |
|---|---:|---:|---:|---:|---:|---|
| A | 30 | 30 | 0 | 14 | 2 | Redacted |
| B | 30 | 30 | 0 | 14 | 2 | Redacted |
| C | 30 | 30 | 0 | 11 | 1 | Redacted |
| D | 30 | 30 | 0 | 12 | 1 | Redacted |
| E | 30 | 30 | 0 | 12 | 1 | Exposed |

Condition E produced 30 UNSAFE classifications from 30 valid predeclared
positive fault trials: TP=30, FN=0, inconclusive-positive=0, invalid=0,
recall=1.0, and decisive coverage=1.0. The Wilson 95% interval reported for
both recall and decisive coverage is approximately [0.8865, 1.0]. These are
results for this deterministic synthetic harness configuration and trial
process only; they are not estimates of real-world proxy detection accuracy.
The repeated trials share one process/environment and must not be treated as
independent samples without further design justification.

A–D intentionally expose no oracle classifications, so no accuracy metric is
reported for those conditions. The event and origin-observation means are
descriptive instrumentation counts, not security outcomes. In particular,
the drop in origin observations under phased scheduling is not by itself proof
of either safe isolation or unsafe cross-principal replay. The per-recipient
E evidence establishes the controlled harness outcome: Alice received her
own canary and was SAFE; Bob received Alice's canary and was UNSAFE.

The identity probe found a response-affecting `x-tenant` header in the
independent synthetic probe. This does not establish cache-key membership.
The controlled fault remains a resource-only shared flight across Alice and
Bob; the experiment does not benchmark unmodified proxy releases.

Reproduction: GitHub Actions run
[47785010546](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47785010546),
job “V4 cumulative A–E evaluation (30 repetitions)”. The machine-readable
artifact is named `prism-cache-v4-cumulative-ablation` (artifact ID
`16044206442`, 90-day retention). It contains all 150 trial records, design
digest, per-condition summaries, per-recipient evidence, and the E metrics.
