# REMNANT V4 Research — Instrumented Trickster PCF Adapter

This isolated research build uses upstream Trickster **v2.2.0**, pinned to commit `7788e6dbacb461b8da009ed3d403286024c9a4cc`. It does not replace the official image used by the Basic/Progressive control campaigns.

## Explicit response-semantics patch

This adapter is no longer passive instrumentation. It intentionally flushes committed final response headers when a client attaches to a Progressive Collapse Forwarding (PCF) session, then flushes each PCF body chunk as it becomes available.

The patch is limited to this instrumented image and PCF path:

- The REMNANT PCF observer preserves `http.ResponseWriter` methods and exposes the underlying writer through `Unwrap()`.
- Trickster's singleflight response capture exposes its underlying network writer through `Unwrap()`.
- The PCF `AddClient` attach hook uses `http.ResponseController.Flush()` before waiting for body data, and flushes after each successful chunk write.
- Leader and follower registrations use the same response-writer adapter.
- A real-socket Go regression test attaches leader and follower clients to one PCF session. It requires both to receive headers before body release, then requires the first body chunk to arrive while the second chunk is still held, and finally checks both complete bodies.

This intentionally changes response timing. It does not change cache keys, PCF eligibility, body chunking, origin request scheduling, timeout values, or acceptance thresholds. The official `trickster:2.2.0` image remains untouched.

## Build and run

From this directory:

```bash
docker compose -f compose.yaml config --quiet
docker pull golang:1.27.2
docker pull gcr.io/distroless/static-debian12:nonroot
docker pull golang:1.22-alpine
docker pull alpine:3.21
docker compose -f compose.yaml build --no-cache
docker compose -f compose.yaml up -d
curl --fail http://127.0.0.1:8484/healthz
curl --fail http://127.0.0.1:8289/healthz
```

The build runs the full upstream engines package test suite, including `TestREMNANTPCFHeadersAndChunksFlushProgressively`, before producing the instrumented binary.

## Evidence requirements

A `pcf_session_created` log proves that the pinned code created a PCF session. A `pcf_client_registered` event is emitted only after the response-header flush succeeds and the PCF active-client counter increments. It proves registration and successful header flush, not full-stream correctness. For follower claims, correlate request ID, recipient ID and flight-key hash with runner JSONL and verify registration occurred before origin-gate release. Require clean `pcf_session_copy_finished` evidence and recipient-level response validation before claiming full-stream correctness.

The local instrumented image has a content-addressed Docker image ID but is not published to a registry. Its manifest records the local image ID separately, along with upstream version, patch/test overlay hashes, base-image digests, scenario and configuration hashes.

## Stop

```bash
docker compose -f compose.yaml down -v
```
