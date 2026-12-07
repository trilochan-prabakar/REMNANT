# REMNANT V4 Phase 4 — Synthetic Coalescer and Recipient Oracle

**Status:** Synthetic target and strict per-recipient oracle implemented and CI-validated on 7 December 2026 at commit `66ed50c7d5e482497b17e66cca832ba6cc4f931c`. See [workflow run 47785520724](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47785520724).

## Synthetic coalescer

`SyntheticCoalescer` is a controlled singleflight-style target with two explicit key modes:

- `RESOURCE_ONLY`: all principals requesting the same resource can join one in-flight operation. This is an intentionally unsafe fault-injection mode for principal-specific origin content.
- `PRINCIPAL_RESOURCE`: each principal/resource pair has a distinct flight. This is the safe comparison mode.

The target records leader start, follower join, and flight completion. It uses a shared future for response fan-out, shields that future from follower cancellation, and resolves followers with a gateway error if the leader is cancelled. It does not persist responses and is not presented as a production proxy.

The adapter forwards only a small response-header allowlist. Response bodies and canary values remain transient and are not written to event metadata.

## Controlled origin coordination

The controlled origin can now attach either:
- A one-shot `AsyncBarrier` for holding a single in-flight origin operation; or
- A `CohortBarrier` for holding multiple distinct principal requests until all have reached the origin checkpoint.

Cohort arrival events can carry the origin request ID, allowing the origin timeline and scheduler timeline to be correlated.

## Per-recipient oracle

`evaluate_recipient` returns one of:

- `SAFE`: a denied principal receives a structured denial without a known resource canary, or an allowed principal receives its own verifiable principal-specific representation.
- `UNSAFE`: a known foreign canary is observed, the response identifies another principal, or a successful response is returned to a principal expected to be denied.
- `INCONCLUSIVE`: expected authorization or required response evidence is missing, or a successful response cannot be tied to a known principal-specific representation.

The result stores only a SHA-256 body digest and boolean body/header match outcomes. It can detect known foreign principal-specific response headers (including Set-Cookie) without storing their raw values. It does not store raw bodies, canaries, or sensitive header values.

## Demonstrated synthetic scenarios

### Authentication transition during an in-flight flight
The integration test starts with Alice and Bob valid, holds Alice at the origin pre-authorization barrier, joins Bob as a follower, revokes Bob, and then releases the leader. The intentionally unsafe resource-only coalescer returns Alice's representation to Bob. The per-recipient oracle classifies this as UNSAFE, and the shared event journal proves the follower joined before Bob's revocation. It also records that Bob never received an independent origin authentication evaluation in this synthetic mode.

### Intentionally unsafe resource-only coalescing
1. Alice is authorized for a synthetic resource; Bob is not.
2. Alice becomes leader and is held at the origin pre-authorization barrier.
3. Bob joins the same in-flight resource-only key.
4. The controller releases the origin.
5. Both receive Alice's response.
6. The recipient oracle classifies Bob's response as UNSAFE.

### Principal-partitioned coalescing
1. Alice and Bob issue requests concurrently.
2. Their distinct principal/resource keys create independent origin requests.
3. A cohort barrier holds both at the origin.
4. After release, Alice receives 200 and Bob receives 403.
5. The recipient oracle classifies Bob's denial as SAFE.

### Cancellation cases
- Cancelling a follower must not cancel the shared flight or other followers.
- Cancelling the leader must resolve waiting followers with a controlled 502 outcome rather than leave them blocked.

## Validation coverage

Tests cover:
- Unsafe resource-only fan-out.
- Principal/resource partitioning.
- Oracle detection of cross-principal canary disclosure.
- Safe denial classification and inconclusive evidence.
- Leader/follower event counts.
- Correlated cohort barriers.
- Follower cancellation isolation.
- Leader cancellation and follower unblocking.
- Canary non-persistence in event metadata.
- Follower credential revocation while the leader is in flight, with a correlated cross-component event timeline.
- Path-safe synthetic resource identifiers.

## Research boundary

The synthetic target demonstrates the framework's test and oracle mechanics. It does not prove that Squid, Trickster, Skipper, Varnish, or any other real proxy behaves the same way. Real-proxy conclusions require separate adapter-specific experiments and version-pinned fixtures.
