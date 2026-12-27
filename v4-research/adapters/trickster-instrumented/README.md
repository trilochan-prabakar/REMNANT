# REMNANT V4 Research — Instrumented Trickster PCF Adapter

This is an isolated, research-only build of upstream Trickster **v2.2.0**. It does not replace the official image used by the Basic/Progressive control campaigns.

## Instrumentation boundary

The build fetches the upstream `v2.2.0` tag (resolved and checked against commit `7788e6dbacb461b8da009ed3d403286024c9a4cc`) and applies a small overlay to `pkg/proxy/engines/objectproxycache.go` and `pkg/proxy/engines/progressive_collapse_forwarder.go`. The overlay emits synchronous structured log observations at:

- PCF eligibility evaluation;
- PCF session creation;
- client registration inside `ProgressiveCollapseForwarder.AddClient`, immediately after its active-client counter increments;
- PCF copy completion.

Events include the runner request ID, synthetic recipient ID, experiment ID, role, and a truncated SHA-256 hash of the internal cache key. Raw cache keys, Authorization values, and synthetic credentials are never logged. The forwarding/cache logic is not intentionally changed.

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

This adapter uses a separate origin and separate proxy port from the uninstrumented Trickster adapter. The official `trickster:2.2.0` image remains untouched.

## Evidence requirements

A `pcf_session_created` log is direct evidence that the pinned code created a PCF session. A `pcf_client_registered` event is emitted from inside `ProgressiveCollapseForwarder.AddClient`, immediately after the session's active-client counter increments. It proves that the writer was registered with that PCF session; it does **not** prove that the complete response stream succeeded. For a follower-registration claim, correlate `remnant_request_id`, `remnant_recipient_id`, and the flight-key hash with the runner JSONL and session event, and verify that registration occurred before the origin gate was released. Separately require clean `pcf_session_copy_finished` evidence and successful recipient-level response validation before making a full-stream correctness claim.

The local instrumented image has a content-addressed Docker image ID but is not published to a registry. Its manifest therefore records the local image ID separately and does not misrepresent it as a registry digest. The manifest also records the upstream source tag, Dockerfile, overlay hashes, builder/runtime image digests, scenario and effective configuration hashes.

## Stop

```bash
docker compose -f compose.yaml down -v
```
