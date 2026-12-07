# REMNANT V4 Phase 2 — Authentication State Controller

**Status:** Implemented and CI-validated on 7 December 2026 at commit `66ed50c7d5e482497b17e66cca832ba6cc4f931c`. See [workflow run 47785520724](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47785520724).

## Model separation

The controller deliberately represents two independent state dimensions:

### Credential validity
- `VALID`
- `EXPIRED`
- `REVOKED`

### Authentication-helper result
- `FRESH`
- `CACHED`
- `DELAYED`
- `FAILED`

The distinction is essential. A cached successful authentication result does not make an expired or revoked credential valid again.

## Decision semantics

| Credential validity | Helper result | Decision |
|---|---|---|
| VALID | FRESH | ALLOW |
| VALID | CACHED | ALLOW |
| VALID | DELAYED | PENDING |
| VALID | FAILED | DENY |
| EXPIRED | Any result | DENY |
| REVOKED | Any result | DENY |
| Unknown principal | N/A | DENY |

A pending helper result is not treated as an authorization success. Callers must wait for a defined transition and re-evaluate.

## Transition rules

Credential validity:
- VALID → EXPIRED or REVOKED
- EXPIRED → VALID (credential renewal) or REVOKED
- REVOKED → VALID (explicit credential replacement)

Authentication-helper result:
- FRESH → CACHED, DELAYED, or FAILED
- CACHED → FRESH, DELAYED, or FAILED
- DELAYED → FRESH, CACHED, or FAILED
- FAILED → FRESH (successful retry)

Invalid transitions raise errors rather than silently rewriting state. Repeating the current state is idempotent.

## Evidence and privacy

- No passwords, bearer tokens, cookies, API keys, or raw credentials are accepted or stored.
- State changes are recorded through the shared event journal.
- Decisions have unique IDs and timestamps.
- Event metadata contains state labels and a principal label, not credential material.
- The controller accepts an explicitly supplied event journal, including an empty journal.

## Validation

Tests cover:
- Fresh and cached success.
- Delayed/pending and failed/denied results.
- Expiry and revocation overriding cached success.
- Credential replacement after revocation.
- Invalid transitions.
- Unknown principals.
- Redacted state-change and evaluation evidence.

## Origin integration

The controlled origin can optionally use this controller for each request. It evaluates the authentication state after a configured pre-authorization barrier, records the decision with the origin request ID, and maps a pending helper result to HTTP 503 rather than treating it as success. This enables a deterministic test in which a credential is revoked while a request is held at the pre-authorization checkpoint.

The origin and controller must share one `EventJournal`; separate journals are rejected so the evidence timeline remains correlatable.

## Scope boundary

This is a deterministic test-state controller, not an authentication provider and not a cryptographic credential validator. It does not decide real-world token expiry from JWTs or call external identity providers. Experiments explicitly set the synthetic state and record when transitions occur. Integration with scheduler checkpoints is developed in the subsequent orchestration phase.
