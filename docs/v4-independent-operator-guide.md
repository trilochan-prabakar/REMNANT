# PRISM-Cache V4 — Independent Operator Reproduction Guide

This guide is intended for an operator who is not the project maintainer. It reproduces the documented software regression suite and synthetic evaluation. It does **not** reproduce the real-proxy Docker matrix or establish independent security review by itself.

## 1. Scope

The reproducible package contains:
- Full V1/V2/V3/V4 pytest regression suite.
- Cumulative synthetic A–E evaluation with 30 repetitions per condition (150 total).
- Two-record labeled reference evaluation.
- Machine-readable JSON outputs for both evaluations.

The real-proxy matrix is a separate Docker-based workflow. Do not infer real-proxy results from this synthetic reproduction.

## 2. Prerequisites

- Linux environment (Ubuntu 24.04 is the recorded maintainer environment).
- Python 3.12.
- Git.
- Docker Engine with permission to start a local Redis container.
- Network access to install Python dependencies.

The repository's `constraints-v4.txt` pins the exact runtime and development dependency versions from the recorded maintainer-operated Ubuntu 24.04 / Python 3.12.3 environment. Record the exact OS, architecture, Python version, Git version, Docker version and package versions used. If a pinned version is unavailable for your platform, stop and report the discrepancy rather than silently removing the constraint.

## 3. Obtain the source

Use the release candidate commit supplied by the project maintainer. For the merged V4 source at the time this guide was written:

```bash
git clone https://github.com/trilochan-prabakar/REMNANT.git
cd REMNANT
git checkout 984d11081438f0b182f1047046e62b100ce60584
git rev-parse HEAD
```

If reproducing a later audited/released commit, substitute the exact commit SHA and record it in the report. Do not use a moving branch name as the only provenance reference.

## 4. Start Redis 7

```bash
docker run --rm -d --name remnant-redis -p 6379:6379 redis:7-alpine
docker exec remnant-redis redis-cli ping
```

Expected health response: `PONG`.

If port 6379 is already in use, use a dedicated isolated Redis service and configure the project to use it according to the existing test configuration. Do not point the experiment at a production Redis instance.

## 5. Install and reproduce

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -c constraints-v4.txt -e ".[dev]"
python -m pip freeze > reproduction-environment.txt
python -m pytest -q
PYTHON_BIN=python OUT_DIR=artifacts/independent-run bash scripts/v4/reproduce_v4_evaluation.sh
```

The reproduction script runs the full pytest suite, the cumulative A–E experiment with 30 repetitions per condition, and the labeled reference evaluation. It asserts 150 total A–E records, 30 attempted/valid and zero invalid records per condition, and E-condition recall of 1.0.

The full pytest suite is run once directly above and once by the reproduction script. This is intentional for a standalone test result plus the script's end-to-end verification; operators may omit the first direct pytest command if they only need the script's combined run.

## 6. Expected output files

Under `artifacts/independent-run/`:
- `v4-cumulative-ablation.json`
- `v4-reference-evaluation-report.json`

Expected cumulative result:
- `record_count = 150`
- 30 attempts, 30 valid, 0 invalid in each of A–E.
- A–D have classifications redacted and must not be used for accuracy comparisons.
- E has 30 UNSAFE classifications for the predeclared synthetic resource-only shared-flight fault.

Expected reference evaluation:
- 2 records total: one synthetic unsafe fault and one synthetic safe negative control.
- Treat this as a loader/metrics contract smoke test, not a statistical performance sample.

The exact pytest count can change as tests are added. The acceptance condition is that the complete suite exits successfully with no failures.

## 7. Preserve provenance and checksums

```bash
git rev-parse HEAD > artifacts/independent-run/source-commit.txt
python --version > artifacts/independent-run/python-version.txt
docker version > artifacts/independent-run/docker-version.txt
uname -a > artifacts/independent-run/system.txt
sha256sum artifacts/independent-run/v4-cumulative-ablation.json \
  artifacts/independent-run/v4-reference-evaluation-report.json \
  reproduction-environment.txt > artifacts/independent-run/SHA256SUMS.txt
sha256sum -c artifacts/independent-run/SHA256SUMS.txt
```

These checksums identify the operator's generated outputs. They are not expected to match the maintainer's previous run because run identifiers, timestamps and environment details can differ.

## 8. Report discrepancies

If any command fails, preserve:
- Exact commit SHA and branch/ref.
- OS, architecture, Python, Docker and Redis versions.
- `reproduction-environment.txt`.
- Full pytest output and reproduction-script output.
- Both JSON reports, if generated.
- The first failing test or assertion and its complete traceback.

Do not edit generated evidence to force the expected counts. Do not include credentials, raw canary strings, raw response bodies, or private target data in a discrepancy report. Report only synthetic labels, error messages and the minimum metadata needed to reproduce the issue.

## 9. What this does not reproduce

- The five-trial-per-target real-proxy matrix for Squid, Skipper and Trickster.
- Real-proxy authentication-state transitions.
- Internal follower-admission or response-streaming lifecycle phases not exposed by the adapters.
- Trickster progressive streaming.
- An independent security audit or scholarly novelty review.

A successful run by another operator should be recorded separately with operator identity/affiliation, date, environment, source SHA, commands, raw outputs, artifact checksums and discrepancies. Until such a run exists, independent second-operator reproduction remains **pending**.
