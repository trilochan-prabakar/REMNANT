# REMNANT V4 — Independent Reproduction Record

## Reproduction environment

- Environment: Ubuntu on WSL2
- Python: 3.12.3
- Source branch: remnant-v4-development
- Source commit: 835146a061d7e5635cdb9d289916070ce261191f
- Reproduction script: scripts/v4/reproduce_v4_evaluation.sh

## Execution results

The maintainer-operated second-environment reproduction completed successfully. It is separate from GitHub Actions, but it is not an independent second-operator reproduction.

- Automated test suite: 523 passed.
- Cumulative A–E experiment: 150 records.
- Repetitions: 30 per condition.
- Valid records: 150.
- Invalid records: 0.
- Condition E: 30 unsafe classifications, 30 true positives,
  zero false negatives, recall 1.0.
- Reference evaluation: 2 records, one safe negative control
  and one unsafe synthetic fault; both correctly classified.

Conditions A–D measure staged evidence availability and do not
constitute detector-accuracy comparisons.

The reference evaluation is a two-record smoke/reference check.
Its point estimates must not be interpreted as broad statistical
validation.

## Evidence files

Stored under artifacts/independent-reproduction/:

- v4-cumulative-ablation.json
- v4-reference-evaluation-report.json
- environment.txt
- system.txt
- commit.txt
- SHA256SUMS.txt

All five data and environment files passed SHA-256 verification
against the generated manifest.

## Independent validation boundary

This reproduction was performed in a local Ubuntu WSL2
environment, separate from GitHub Actions.

It validates the documented synthetic evaluation and test suite.
It does not independently reproduce the real-proxy Docker matrix,
nor establish universal detection accuracy across arbitrary proxies.

## CI cross-reference

Latest GitHub Actions candidate-head run:
https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955

All seven jobs passed on candidate commit `98a217a98878eab3e009f76a55102efeb570791a`. The WSL2 reproduction source commit remains `835146a061d7e5635cdb9d289916070ce261191f`.

## Release status

This record documents validation evidence only.
This record is validation evidence only. It does not by itself authorize tagging,
publishing, or declaring a V4 release.
