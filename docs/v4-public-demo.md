# REMNANT V4 / PRISM-Cache — Public Demonstration

This is the reproducible public demonstration for the V4 research harness. It contrasts an intentionally unsafe synthetic request-coalescing policy with a principal-partitioned safe control, then verifies and exports the evidence from both runs.

> **Scope:** both scenarios are deterministic synthetic harness demonstrations. They are not observations from Squid, Skipper, Trickster, or an arbitrary production proxy. Consult the separately recorded real-proxy matrix for those limited black-box observations.

## Requirements

- Python 3.12+
- The REMNANT V4 branch installed in an active virtual environment
- No Redis, Docker, external service, credentials, or network target is required for this synthetic demonstration

Install from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

## Run the complete demonstration

```bash
bash scripts/v4/run_public_demo.sh
```

The script runs two isolated experiments:

1. **Unsafe control:** Alice becomes the leader; Bob joins a resource-only in-flight request. Bob's credential is revoked after follower admission. The synthetic shared flight returns Alice's representation to Bob, which the recipient oracle classifies as `UNSAFE`.
2. **Safe control:** requests are partitioned by principal and resource. After Bob's credential is revoked, Alice receives HTTP 200 and Bob receives HTTP 403 with no principal representation. The oracle classifies Bob's outcome as `SAFE`.

The script then verifies both event and decision hash chains, exports body-free evidence, and validates the expected outcomes. A successful run ends with a machine-readable `summary.json` in the output directory.

## Expected comparison

| Observation | Unsafe control | Safe control |
|---|---:|---:|
| Alice / leader response | HTTP 200 | HTTP 200 |
| Bob / follower response | HTTP 200 | HTTP 403 |
| Principal representation received by Bob | Alice's representation | None |
| Bob's oracle classification | `UNSAFE` | `SAFE` |
| Evidence integrity verification | Valid | Valid |

## Output files

The default output directory is `artifacts/v4-public-demo/`. Each execution uses a UTC timestamp in its SQLite database filenames.

- `unsafe-run.json`, `safe-run.json`: concise run observations and run identifiers
- `unsafe-verify.json`, `safe-verify.json`: hash-chain verification results
- `unsafe-evidence.json`, `safe-evidence.json`: body-free evidence exports
- `unsafe-*.sqlite3`, `safe-*.sqlite3`: the corresponding local evidence databases
- `summary.json`: validated side-by-side result summary

To use another output directory:

```bash
OUT_DIR=reports/my-v4-demo bash scripts/v4/run_public_demo.sh
```

The script is also run in GitHub Actions. The workflow uploads its generated output as the `prism-cache-v4-public-demonstration` artifact, providing a fresh, independently rerunnable public CI demonstration.

**Verified public CI demonstration:** [workflow run 47844228209](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47844228209), public-demonstration job passed. Artifact `16069779319` (`prism-cache-v4-public-demonstration`, SHA-256 `1f52ceb50762e5c71ce8f0193fdc17fb14e11a66174b0d0f8a19bd68a504d8c5`) contains both SQLite databases, both body-free evidence exports, verification outputs, and the validated `summary.json`.

## Interpretation

The unsafe result is produced by an explicitly injected synthetic resource-only coalescing policy. It demonstrates that the harness can coordinate the declared state transition, preserve recipient-specific evidence, and classify a known synthetic cross-principal representation transfer.

The safe result is a control showing the expected behavior when the synthetic flight key partitions by principal and resource. Neither result establishes how an unmodified real proxy behaves. Real-proxy claims must be based only on the pinned integration matrix and its recorded evidence; inconclusive outcomes remain inconclusive.
