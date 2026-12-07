# REMNANT V4 Phase 5 — Durable Evidence and Integrity

**Status:** Transactional SQLite evidence store and CLI implemented and CI-validated on 7 December 2026 at commit `66ed50c7d5e482497b17e66cca832ba6cc4f931c`. See [workflow run 47785520724](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47785520724).

## Delivered

`V4EvidenceStore` is a separate V4-only SQLite database. It does not migrate, reuse, or modify V1/V2/V3 evidence schemas.

### Stored run metadata
- Run and experiment identifiers.
- Status and timestamps.
- Optional SHA-256 digest of the sanitized experiment configuration.
- Event and decision counts.
- Final event-chain and decision-chain hashes.

### Event evidence
- Immutable event identifiers and contiguous sequence numbers.
- Event type and timestamp.
- Request correlation ID and synthetic principal label.
- Allowlisted, scalar-only metadata.
- Previous hash and current event hash.

### Recipient decisions
- Decision ID and principal label.
- SAFE / UNSAFE / INCONCLUSIVE classification.
- Expected authorization state and observed HTTP status.
- Returned principal label.
- Boolean own/foreign canary and foreign-header matches.
- Body SHA-256 digest.
- Generic decision reason.
- Previous hash and current decision hash.

Raw response bodies, canary values, cookies, tokens, and sensitive header values are not stored.

## Integrity model

Events and recipient decisions have separate ordered hash chains. Each row hash incorporates the previous row hash and a canonical JSON representation of the row's evidence fields. The run record stores both chain heads.

`verify_run(run_id)` checks:
- Expected row counts.
- Contiguous event sequence.
- Previous-hash linkage.
- Recomputed event hashes.
- Recomputed recipient-decision hashes.
- Final chain heads against the run record.

The tests deliberately modify an event row and a decision row and verify that integrity checks fail.

## Transaction behavior

A run, its event records, its recipient decisions, and its chain heads are written in one `BEGIN IMMEDIATE` transaction. A failed or duplicate run insert rolls back without corrupting an existing run.

## CLI integration

The `remnant-v4` command provides `validate-config`, `demo`, `verify`, `list`, and `export` subcommands. The demo delegates to the reusable multi-principal synthetic experiment runner and persists a separate recipient decision for every participant. The demo runs both the intentionally unsafe resource-only coalescer and the principal-partitioned comparison, then persists the event and recipient-decision evidence. See [V4 usage](v4-usage.md).

## Important limitation

The hash chains are tamper-evident against accidental or partial modification. They are not a cryptographic signature or an external trust anchor: an attacker with write access to the entire database could rewrite all rows and recompute both chains. A later phase should support optional signed/externally anchored chain heads. SQLite file permissions and secure storage remain the operator's responsibility.

## Validation

Tests cover successful persistence, dual-chain verification, event tampering, decision tampering, duplicate-run rollback, empty runs, invalid configuration digests, and absence of raw body/canary values from exported evidence.
