# Phase 0 — Evidence Validation Prototype

## Objective

Prove that a real browser can negotiate HTTP/3, reuse one QUIC connection across two eligible origins (or demonstrably not reuse it in controls), and produce a traceable evidence chain from the browser request through the proxy to the intended or unintended tenant backend.

This phase is an evidence feasibility gate, not a full framework build.

## Experimental topology

- Browser client: pinned Chromium/Chrome for Testing build, launched with a fresh isolated profile.
- Origins: `tenant-a.lab.test` and `tenant-b.lab.test`.
- Name resolution: both names resolve to the same controlled lab address and UDP listener.
- TLS: a lab-only certificate whose SANs cover both names.
- HTTP/3 endpoint: one instrumented Go HTTP/3 gateway using a pinned quic-go release.
- Backends: two separate Go tenant services with immutable identities `tenant-a` and `tenant-b`.
- Capture: loopback/interface PCAPNG, Chromium NetLog, and a lab-only SSLKEYLOGFILE.
- Analysis: pinned Wireshark/TShark for decryption and HTTP/3 dissection; a versioned NetLog parser.
- Migration: disabled for the first experiment family; migration and CID rotation are separate later dimensions.

The gateway must route by each request's HTTP authority in the correct configuration. A separate, explicit laboratory fault mode may deliberately bind routing to connection-establishment metadata. Fault modes must never be enabled outside the isolated lab.

## Why Chromium first

The initial client is Chromium because its current NetLog event definitions expose a useful request-to-session dependency and explicit QUIC session-pool reuse events. The parser must be pinned to the tested browser build because Chromium explicitly states NetLog event ordering, format, and parameters are not stable APIs.

Candidate events to validate in the pinned build:

- `QUIC_SESSION_POOL_USE_EXISTING_SESSION`: request reuses an existing session; includes a session source dependency, destination, and reason.
- `HTTP_STREAM_REQUEST_BOUND_TO_QUIC_SESSION`: associates the HTTP stream request with the QUIC session source.
- `QUIC_SESSION`: session metadata, including connection identifiers in supported builds.
- `QUIC_CHROMIUM_CLIENT_STREAM_SEND_REQUEST_HEADERS`: request headers.
- `QUIC_CHROMIUM_CLIENT_STREAM_READ_RESPONSE_HEADERS`: response headers.
- `QUIC_SESSION_ORIGIN_FRAME_RECEIVED`: record if present; do not require it for all valid coalescing cases.

The exact event names and parameter shapes are version-specific acceptance inputs, not hard-coded protocol truths. The parser must fail closed when required fields are absent.

## Evidence chain

For each unique request ID (for example `QBT-0001`):

1. Browser automation records the requested URL, request ID, expected tenant, and result.
2. NetLog links the request to a QUIC session source and records the request authority.
3. NetLog session metadata and packet capture provide connection-ID evidence. The parser records all observed CID aliases; it must not assume one CID remains constant for the entire connection.
4. Decrypted packet evidence independently identifies HTTP/3 request headers, authority, and stream ID.
5. The gateway records request ID, authority, connection-instance ID, stream ID where supported by the pinned server API, selected route, and upstream destination.
6. The backend records receipt of the request ID and its own immutable tenant identity.
7. The response carries a lab-only tenant identity marker, which the browser records and the analysis layer cross-checks against backend receipt.

A request ID joins request-level observations. It does not substitute for connection or stream evidence. A browser-local session source ID, server-local connection instance ID, and QUIC CID are distinct identifiers; the correlator must link them through explicit observations rather than treating them as interchangeable.

## Initial experiment sequence

### Reuse candidate

1. Start the gateway and both backends.
2. Verify both origin names resolve to the same lab endpoint.
3. Verify the certificate covers both origin names.
4. Start capture, key logging, and NetLog before browser traffic.
5. Request a non-cacheable, unique resource from tenant A.
6. Wait for the response and confirm HTTP/3 ALPN.
7. Request a non-cacheable, unique resource from tenant B.
8. Confirm whether Chromium explicitly attached the B request to the existing A session.
9. Decrypt the capture and independently verify the two authorities and stream IDs on one QUIC connection.
10. Correlate proxy route and backend receipt for both request IDs.
11. Stop capture, hash artifacts, and sanitize any shareable evidence.

### Controls

- Fresh-profile/fresh-connection control.
- Coalescing-prevented control (for example, a controlled certificate or endpoint mismatch).
- HTTP/2 fallback control.
- HTTP/3 unavailable control.

A control that fails to exercise its intended connection condition is recorded as unexercised/INCONCLUSIVE for the relevant security assertion, not silently counted as SAFE.

## Normalized evidence event

All source adapters emit append-only JSONL events conforming to `schemas/evidence-event.schema.json`. Raw source artifacts remain immutable and are referenced by SHA-256, source type, parser version, and sanitized artifact path. Preserve both wall-clock time and source-local sequence/order; do not rely on cross-process wall-clock ordering alone.

Required event categories:

- experiment and scenario configuration;
- browser request lifecycle and negotiated ALPN;
- browser request-to-session attachment and connection metadata;
- decrypted HTTP/3 stream and authority;
- proxy request, route decision, and upstream selection;
- backend request receipt and backend tenant identity;
- response tenant identity;
- capture/parser errors and missing-evidence markers.

## Oracle requirements

A valid `UNSAFE` result requires all of the following:

- the request ID is uniquely correlated;
- the request authority identifies tenant B;
- independent client/wire evidence establishes the relevant connection and stream;
- the proxy records the selected upstream;
- the backend independently records receipt of that request ID under tenant A (or another unintended tenant);
- evidence provenance is intact and no contradictory event invalidates the chain.

A valid `SAFE` result requires positive evidence of the scenario's required connection behavior and positive evidence that the expected tenant backend received the request. Absence of a wrong-tenant event is not sufficient.

Missing connection, stream, route, backend, or response evidence; conflicting tenant identities; duplicate request IDs; malformed records; or unverified protocol fallback produce `INCONCLUSIVE`.

## Phase 0 acceptance tests

1. HTTP/3 ALPN negotiation is positively identified.
2. A real cross-origin reuse run is positively identified by browser session attachment.
3. Decrypted packet evidence corroborates that both requests used the same QUIC connection and distinct HTTP/3 request streams.
4. Both request authorities are recovered from decrypted HTTP/3 headers.
5. Connection identifiers are linked across browser and packet evidence without assuming a fixed CID.
6. The gateway's request-to-connection association is recorded.
7. The gateway's route decision and upstream destination are recorded.
8. The backend independently records the unique request ID and tenant identity.
9. Response tenant identity agrees with backend receipt.
10. Fresh-connection control is distinguished from actual reuse.
11. Coalescing-prevented and HTTP/2 fallback controls are not misreported as HTTP/3 reuse.
12. Removing any mandatory evidence field causes INCONCLUSIVE.
13. Contradictory client, proxy, or backend evidence causes INCONCLUSIVE.
14. Duplicate IDs and out-of-order event delivery are handled deterministically.
15. A clean-checkout reproduction recreates the lab and produces the documented evidence artifacts.

## Feasibility gates and fallback rules

- If Chromium NetLog in the pinned version does not expose enough session/CID linkage, investigate a Chromium test build or a browser instrumentation hook; do not infer linkage from timing alone.
- If packet decryption does not expose HTTP/3 streams and headers, stop and resolve keylog/capture configuration before proceeding.
- If the chosen Go HTTP/3 server cannot expose stream identity through a supported API, add a narrowly scoped server-side instrumentation layer or select a different instrumentable endpoint. Do not fabricate stream IDs.
- Firefox is a second client adapter after the Chromium evidence chain is proven. Its documented `about:logging` HTTP/3 preset and `network.http.http3.enable_qlog` setting are candidate sources; validate actual fields and versions.
- Proxy implementation comparison is deferred until the evidence chain works end-to-end for the controlled gateway.

## Security handling

The lab uses synthetic data and lab-only certificates. Keylogs and sensitive NetLogs must never be committed or published. Store raw artifacts outside Git, enforce restrictive permissions, publish sanitized derived evidence only, and record artifact hashes and retention metadata.
