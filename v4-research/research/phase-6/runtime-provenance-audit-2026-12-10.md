# Phase 6 — Runtime Provenance Audit

**Date:** 2026-12-10  
**Workflow:** [Phase 6 adapter smoke, run 48557588437](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48557588437)  
**Validated source commit:** `53bb66aea5de9a856b645b113e2d01391bd6effa`  
**Result:** Both advanced proxy environments started and passed their route smoke tests.

## Runtime identities captured from the workflow artifact

Artifact:
- Name: `remnant-v5-phase-6-adapter-smoke-logs`
- ID: `16411137142`
- SHA-256: `7021dd2b26181efd416113a32652d8f417b3da5f0f47ce24b2bbcd1bf8b51cde`

| Component | Observed version/reference | Immutable identity | Platform |
|---|---|---|---|
| Varnish | `varnish:9.1.0`; runtime log reports `varnish-9.1.0`, revision `ffd36e9db9a1ec2bf6637deda180a87d40a13d0f` | `varnish@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff` | linux/amd64 |
| ATS | `trafficserver/trafficserver:10.2.1`; records.yaml loaded | `trafficserver/trafficserver@sha256:f39a4bce59984fe97a916e99ec15ddfa8c22cdaa7c5843aeff37526ef5d24220` | linux/amd64 |

The locally built controlled-origin images were separately identified:
- Varnish campaign origin image ID: `sha256:1e3abf97fccadaf78cabfbc16c0f18004113b87886bf28ac2bacf0ec64c9ba63`.
- ATS campaign origin image ID: `sha256:16a311c0779a1184c97c03ffd749273ae78c52eb496d2b85212245ba2281e76d`.

These local origin image IDs are not registry digests. They are tied to the checked-out source revision and build context.

## Runtime observations

- Varnish 9.1.0 started and served the controlled-origin health response through the proxy.
- ATS 10.2.1 started, loaded `/opt/etc/trafficserver/records.yaml`, and served the controlled-origin health response through the proxy.
- Both Compose configurations passed validation.
- Both containers were shut down after the test.
- Varnish emitted an `mlock()` VSM warning due to the runner's memory-lock limit; the child process started successfully and the route smoke passed. This warning is retained as environment metadata, not silently discarded.

## Provenance lock

The proxy image references are now pinned in Compose using the observed immutable digests:
- Varnish: `varnish:9.1.0@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff`.
- ATS: `trafficserver/trafficserver:10.2.1@sha256:f39a4bce59984fe97a916e99ec15ddfa8c22cdaa7c5843aeff37526ef5d24220`.

## Evidence boundary

This artifact establishes image identity, process startup, configuration loading and basic request routing. It does not establish cache hit/miss correctness, request coalescing, busy-object waiter attachment, read-while-writer behavior, open-read-retry behavior, per-recipient eligibility, or T1/T2 support. Those require the separate Phase 6 research campaign and independent audit.
