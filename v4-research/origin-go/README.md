# REMNANT V4 Research — Controlled Go Origin

A deterministic HTTP origin fixture for V4 research phase-controlled proxy experiments. This is additive and does not modify the V1–V4 runtime.

## Build and test

Requires Go 1.22+ and no third-party dependencies.

    go test ./...
    go vet ./...
    go run ./cmd/remnant-origin -data-listen 127.0.0.1:8088 -control-listen 127.0.0.1:8089 -event-log ./artifacts/origin-events.jsonl

Both listeners default to loopback. Keep the control listener private. If it must be reachable on an isolated container network, bind only to a private lab interface and set REMNANT_CONTROL_TOKEN.

## Configure a trial

POST JSON to /v1/control/experiments on the control listener:

    {
      "experiment_id":"e10-trial-001",
      "trial_id":"trial-001",
      "scenario_id":"E10",
      "status":200,
      "headers":{"Cache-Control":"public, max-age=60","Content-Type":"text/plain"},
      "chunks":["first-","second"],
      "chunk_variants_by_header":{
        "X-Remnant-Context-Tenant":{
          "tenant-a":["tenant-a-first-","tenant-a-second"],
          "tenant-b":["tenant-b-first-","tenant-b-second"]
        }
      },
      "hold_headers":true,
      "hold_body":false,
      "gate_after_first_chunk":true
    }

Send the leader/followers through the proxy to the data listener at /v1/response?experiment_id=e10-trial-001. Set X-Remnant-Recipient to a synthetic label.
For progressive recipient-specific canaries, use `chunk_variants_by_header`. Each selected value must provide exactly one replacement body string per configured chunk. The origin preserves the chunk count and release barriers while selecting the recipient's chunk sequence. Do not use the single-body `body_variants_by_header` field with a chunked scenario: it intentionally replaces the response with one body and would invalidate T2's later-chunk gate.


Control actions:
- POST /v1/control/experiments/{id}/release-headers
- POST /v1/control/experiments/{id}/release-body
- POST /v1/control/experiments/{id}/release-chunk
- POST /v1/control/experiments/{id}/abort
- GET /v1/control/experiments/{id}/state
- DELETE /v1/control/experiments/{id}/delete
- GET /v1/control/events?after=0&limit=1000

If configured, pass X-Remnant-Control-Token on every control request.

## Phase semantics

T0: set hold_headers=true, launch leader and wait for its origin arrival event, launch followers, then release headers.

T1: set hold_body=true, launch leader, wait until headers are observed by the runner, launch followers, then release body.

T2: provide at least two chunks and set gate_after_first_chunk=true. The first chunk is emitted after headers/body gates open; each release-chunk advances a shared barrier by one later chunk for all active requests.

Gate changes are explicit synchronization operations. No sleeps are used to trigger a phase transition. The same release applies to every request associated with the experiment.

## Evidence and safety

Events use schema version 1.0.0 and include unique event IDs, monotonically increasing sequence numbers, UTC timestamps, process-relative monotonic nanoseconds, evidence grade/source and synthetic correlation fields. Chunk events contain byte counts and SHA-256 digests, not response bodies. Authorization, Cookie and arbitrary request headers are never logged. An origin request ID proves only that the origin observed a request; it does not prove proxy follower attachment.

Limits: 1 MiB control JSON, 4 MiB total body, 128 chunks, 64 configured headers. Hop-by-hop and transport-owned headers are rejected. Use synthetic identities/data and isolated local proxies only. This is a research fixture, not a production origin.
