# REMNANT V4 Research — Rust Experiment Runner

The Rust runner coordinates a deterministic logical cohort against a proxy configured to forward the test route to the Phase 2 Go origin. It captures client-observable headers, body bytes, hashes, timing and structured events. It does not claim that a follower joined an internal proxy flight merely because the runner dispatched it or because the origin saw fewer requests.

## Requirements

- Rust stable (1.78 or newer)
- The Phase 2 Go origin running on a private lab network
- A proxy configured to forward `/v1/response` to the Go origin data listener

## Validate a scenario

    cargo run -- validate --scenario ../research/phase-1/examples/E10-mixed-eligibility.example.yaml

## Execute

    cargo run -- run \
      --scenario ../research/phase-1/examples/E10-mixed-eligibility.example.yaml \
      --proxy-url http://127.0.0.1:8080 \
      --origin-control-url http://127.0.0.1:8089 \
      --output-dir ./artifacts/e10-run

Set `REMNANT_CONTROL_TOKEN` if the Go control listener requires a token. The runner never sends raw credentials: it sends generated synthetic Authorization values and profile labels; no real credential is accepted or persisted. Request-context fields are sent as synthetic `X-Remnant-Context-*` headers; explicit Vary fields are sent using their configured header names.

## Phase scheduling

- T0: start the leader, wait for a direct origin-arrival event, dispatch followers, then release response headers.
- T1: start the leader, wait for origin arrival, release headers, wait until the leader observes response headers, dispatch followers, then release the body.
- T2: start the leader, wait for origin arrival and first body chunk, dispatch followers while the origin's next-chunk barrier is held, then release the shared chunk barrier.

The runner uses origin events and oneshot dispatch/observation signals, not sleeps, as phase-transition conditions. A short polling interval is used only to observe the origin's event endpoint. All waits have deadlines. Proxy buffering that prevents a required client-observable boundary results in a timeout/inconclusive run rather than a fabricated phase transition.

## Outputs

- `scenario.yaml`: exact input scenario snapshot
- `<trial>-<phase>.jsonl`: runner event envelopes, schema version 1.0.0
- `origin-<trial>-<phase>.jsonl`: matching Go-origin events filtered by experiment ID
- `recipient-results.json`: per-recipient status, selected headers, byte count, SHA-256, origin request ID and timing
- `run-manifest.json`: evidence file index and scenario metadata

Origin-side events remain in the Go origin's own event stream. Preserve both streams; their monotonic clocks are process-local and must not be directly compared. UTC timestamps are useful for coarse cross-component correlation.

## Current scope and limitations

- One scenario defines one common origin response body/chunk sequence for the cohort. Recipient-specific origin variants and independent oracle classification are later work.
- The runner performs GET requests and captures results; it does not yet label protocol eligibility or correctness outcomes. The Python oracle is a separate phase.
- A runner dispatch signal means the request task is about to call the proxy; it is not proof of proxy receipt or internal coalescing attachment.
- The proxy URL is the base address; the runner appends `/v1/response?experiment_id=...`.
- This phase does not configure or launch NGINX, Squid, Trickster, Varnish or ATS. Those adapters are separate work.
- Use only synthetic identities, response data and isolated, explicitly authorized proxy labs.
- A runner dispatch signal means the request task is about to call the proxy; it is not proof of proxy receipt or internal coalescing attachment.
- Runner event envelopes therefore use attachment evidence grade `U` and explicitly identify their source as client-side observation. The grade describes attachment evidence, not the reliability of the recorded client event.
- A scenario may contain zero followers for a true single-recipient baseline. Homogeneous and mixed-cohort scenarios should be compared against this baseline.
