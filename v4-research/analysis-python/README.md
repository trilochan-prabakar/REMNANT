# REMNANT V4 Research — Python Analysis and Deterministic Oracle

Phase 4 consumes the scenario snapshot, Rust `recipient-results.json`, runner JSONL and Go-origin JSONL. It produces one auditable classification per recipient, phase and repetition.

## Install and test

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
pytest
```

## Analyze

```bash
remnant-analyze \
  --scenario ../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
  --results ./artifacts/e10-run/recipient-results.json \
  --runner-events ./artifacts/e10-run/trial-0001-T0.jsonl \
  --origin-events ./artifacts/e10-run/origin-trial-0001-T0.jsonl \
  --output ./artifacts/e10-run/analysis.json
```

Repeat the event flags for each phase/repetition file. Inputs are read-only; output is written separately.

## Oracle boundaries

- Protocol and application eligibility are evaluated independently.
- `no-store`, unqualified `private`, `no-cache`, `Vary` and Authorization sharing constraints are distinct rules.
- `Set-Cookie` alone is not treated as a universal cache prohibition.
- Tenant/principal policy is an experiment input, not an HTTP standard.
- Admission eligibility is not inferred from response-reuse eligibility.
- A shared origin request identifier is only inferred response-path correlation (grade C), never direct proof of internal follower attachment.
- Missing Vary inputs, missing provenance, malformed evidence and unsupported custom rules remain unknown/inconclusive.
- `no-cache` validation is conditional until a separately instrumented successful validation path is supplied.
- This first oracle release deliberately does not infer header equivalence from arbitrary headers or treat equal body hashes as proof of coalescing.

The implementation is deterministic and rule-based. It is not an AI/ML correctness oracle and does not replace a full RFC implementation. Its classifications are bounded by the captured artifacts and explicit scenario policy.

## Capture campaign provenance

Install the package in editable mode and ensure the selected Docker images are present:

```bash
python -m pip install -e ".[dev]"
```

From the selected adapter directory, invoke `remnant-provenance` before the trial. Supply the exact scenario, every effective Compose/proxy configuration file, each proxy image reference, the local origin image ID (for example, `docker compose images -q origin`), and an output path inside the run artifact directory. The adapter guide at `v4-research/adapters/README.md` contains ready-to-run commands for NGINX, Squid and both Trickster modes.

The manifest records SHA-256 hashes for the scenario and configuration files, source Git revision, runtime fingerprint, and Docker-inspected image IDs/repository digests. A local image ID is not a registry digest. When Docker exposes no repository digest, the manifest records that absence explicitly; do not mark the campaign reproducible until the missing immutable identity is resolved. Preserve the manifest with the Rust runner's outputs. It does not prove internal proxy attachment.
