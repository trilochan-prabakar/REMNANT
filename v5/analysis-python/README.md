# REMNANT V5 — Python Analysis and Deterministic Oracle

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
