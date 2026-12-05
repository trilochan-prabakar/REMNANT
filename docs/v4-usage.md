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

## Run a declared experiment configuration

Use the included configuration:

```bash
remnant-v4 validate-config --path examples/v4/follower-revocation.yml
remnant-v4 demo --config examples/v4/follower-revocation.yml
```

The reusable runner accepts 2-16 synthetic principals. The first configured principal is deterministically made the leader for a resource-only flight; the remaining participants are confirmed as followers before the configured revocation transition is applied. With principal/resource keying, the runner waits for the full origin cohort. Every participant receives an independent oracle decision, and all decisions are stored in the run evidence.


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

## Experiment configuration

V4 includes a strict YAML configuration loader. It accepts only synthetic principal labels, resource labels, authentication state labels, coalescing key mode, and a bounded schedule timeout. It does not accept target URLs, credentials, arbitrary headers, executable content, or control-plane endpoints.

Example:

```yaml
schema_version: 1
experiment:
  id: auth-transition-demo
  name: Authentication transition during coalescing
resource:
  id: report-1
coalescing:
  key_mode: resource_only
schedule:
  timeout_seconds: 5
principals:
  - label: alice
    credential_state: valid
    result_state: fresh
    resources: [report-1]
  - label: bob
    credential_state: valid
    result_state: cached
    resources: [report-1]
```

Validate and fingerprint it from the CLI:

```bash
remnant-v4 validate-config --path experiment.yml
```

Load and fingerprint it from Python:

```python
from remnant.v4 import V4ConfigLoader

config = V4ConfigLoader().loads(open("experiment.yml", encoding="utf-8").read())
print(config.sha256)
```

The SHA-256 digest is suitable for linking a sanitized configuration to an evidence run. The raw YAML is not automatically persisted.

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
