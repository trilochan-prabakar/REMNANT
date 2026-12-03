# REMNANT V4 — Usage

## Install

From the repository root with Python 3.12+:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

The V4 CLI is registered as `remnant-v4`.

## Run the synthetic comparison

### Intentionally unsafe resource-only coalescing

```bash
remnant-v4 demo --mode unsafe
```

This holds Alice's origin request, joins Bob as a follower, revokes Bob while the leader is in flight, then releases the leader. The synthetic resource-only key shares Alice's response with Bob. The expected oracle outcome is `unsafe`.

### Principal-partitioned coalescing

```bash
remnant-v4 demo --mode safe
```

This creates independent principal/resource flights, holds both requests at a cohort barrier, revokes Bob, and releases both. Alice should receive 200 and Bob should receive 403. The expected oracle outcome is `safe`.

Both modes are synthetic controlled demonstrations. They do not establish how any real proxy behaves.

## Evidence commands

The default evidence database is `reports/v4-evidence.sqlite3`, which is ignored by Git.

```bash
# List saved runs
remnant-v4 list

# Verify event and decision hash chains
remnant-v4 verify --run-id <RUN_ID>

# Export a body-free JSON evidence bundle
remnant-v4 export --run-id <RUN_ID> --output reports/v4-export.json
```

Override the database path with `--database` on any command.

## Python API

```python
from remnant.v4 import (
    AuthStateController,
    EventJournal,
    OriginLab,
    SyntheticCoalescer,
    V4EvidenceStore,
)
```

The package API is intentionally additive. Existing V1/V2/V3 modules and evidence stores remain unchanged.

## Interpretation

- The unsafe mode is an intentional fault-injection control, not a claim that all resource-only proxies are vulnerable.
- The safe mode partitions flights by principal and resource in this synthetic fixture.
- `SAFE` is limited to the observations and policy declared in that experiment.
- `UNSAFE` means a policy violation or known foreign principal-specific value was observed.
- `INCONCLUSIVE` must not be converted to safe by default.
- Hash-chain verification detects partial/accidental tampering but is not an external signature or immutable storage anchor.
