# REMNANT V5 — Phase 14 Plan

**Phase:** 14 — Varnish T2 synchronized backend/client TCP delivery trace  
**Status:** Complete — successful 120-attempt TCP metadata capture and artifact audit (run #25)  
**Date opened:** 2026-12-22  
**Depends on:** Phase 13 balanced-order replication

## Motivation

Phase 13 preserved three no-follower attempts that timed out at the five-second leader first-body-chunk barrier without a later client-visible chunk. In all three, the origin event stream recorded the first chunk write/flush immediately after response headers; the origin later recorded cancellation at cleanup. The runner recorded HTTP 200 headers but zero body bytes.

The origin's origin_chunk_sent event is emitted after io.WriteString and http.Flusher.Flush return. That establishes a completed application-level write/flush call, not delivery to Varnish's TCP receive queue. Phase 14 therefore adds packet-level observation rather than treating origin events as transport proof.

## Research question

For pinned Varnish 9.1.0 no-follower T2 attempts, what packet-level evidence is present on the origin-to-Varnish backend path and the Varnish-to-runner client path before the five-second first-chunk barrier expires?

## Frozen design

- 30 balanced-order blocks; one attempt for each 8, 16, 24 and 32 KiB first-chunk variant per block (120 attempts).
- Reuse the Phase 13 Latin-square rotation and the same four frozen scenario files.
- No followers in any scenario.
- Same pinned Varnish image digest, VCL, Compose topology, origin implementation, runner timeouts, later chunks and release gates.
- Capture TCP metadata on the GitHub Actions host for service ports 8084 (published Varnish), 80 (Varnish container listener) and 8088 (origin backend).
- Use a 96-byte packet snap length. Do not retain raw packet payloads or a PCAP in the uploaded artifact. Export only timestamps, interface, addresses, ports, TCP stream/sequence/acknowledgment, payload length, flags and retransmission marker to a tab-separated packet metadata file; then delete the temporary PCAP.
- Retain the existing runner and origin JSONL event logs for UTC correlation. Process-relative monotonic clocks are not compared across components.
- Validate that origin request-received and runner request-dispatched UTC timestamps are close in the same CI host clock domain; report the observed offset distribution instead of assuming process monotonic clocks are interchangeable.
- Reconcile packet observations against each attempt's runner UTC interval. Because capture on the any interface can observe the same packet on more than one interface, packet counts are observations, not unique wire-packet counts.

## Primary measures

For each attempt, report:
- runner barrier outcome and whether any body bytes were observed;
- origin first-chunk write/flush event and origin cancellation event;
- backend-direction TCP payload-segment observations (source port 8088);
- client-direction TCP payload-segment observations (source port 80 or 8084);
- TCP retransmission markers when decoded;
- request-dispatch to origin-receive UTC offset;
- capture coverage and parser completeness.

The key comparison is whether backend payload segments are visible before timeout while client-direction payload segments are absent, or whether the backend payload itself is absent. Packet metadata is transport-path evidence, not proof of Varnish internal buffering state.

## Integrity and exclusion rules

- All 120 scheduled attempts remain in the ledger.
- Missing reports, runner failures, absent captures and incomplete packet metadata remain explicit; none are silently replaced.
- A successful workflow validates collection and reconciliation, not the correctness of any proxy behavior.
- Do not infer unique packet counts from an any-interface capture.
- Do not compare origin and runner monotonic_ns values; they are process-relative.
- UTC timestamps are used for cross-component correlation with measured offsets and caveats.
- No raw packet payloads, Authorization values or response bodies are uploaded.

## Interpretation limits

Results apply only to this synthetic no-follower fixture, pinned Varnish image/VCL and GitHub Actions network topology. Packet observations can localize whether TCP payload was observed on either side, but cannot establish Varnish internal queueing, buffering, fetch state or a product defect. No follower attachment or authorization conclusion is tested in this phase.

## Completion gate

The phase is complete only if the workflow:
1. runs all 120 scheduled attempts;
2. starts and stops the TCP capture cleanly;
3. exports a non-empty packet metadata file and removes the raw PCAP;
4. reconciles all attempt directories and clock-offset samples;
5. uploads runner/origin logs, packet metadata, capture diagnostics and a machine-readable summary.



## First execution audit — 2026-12-22

See [Phase 14 execution and evidence audit](phase-14-execution-and-evidence-audit-2026-12-22.md). All 120 schedules ran and balanced ordering was preserved. tcpdump recorded 10,820 packets with zero kernel drops, but offline tshark extraction failed on PCAP read permissions; the TSV is empty and no packet-path conclusion is available. The artifact was retained, including all partial/incomplete attempt records. A first correction using privileged tshark also failed (run #11). Run #16 then showed that runner ownership/mode 0644 did not resolve tshark's workspace-path read denial, despite a successful campaign. The current follow-up stages the PCAP under /tmp with explicit runner ownership, records path permissions, checks readability, and parses the staged copy. This remains unvalidated. Phase 14 remains open pending a successful rerun and artifact audit.


## Successful execution and artifact audit — 2026-12-22 (run #25)

The corrected workflow completed successfully: [GitHub Actions run #25](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51088385451), source revision `a5913ea9d06cd7f647349fe4bf0cbec63e8827ff`. All ten job steps passed, including runner/oracle tests, four frozen scenario validations, the balanced-order 120-attempt campaign, reconciliation and artifact upload.

Artifact ID `17561345592`; ZIP SHA-256 `83b73573fecd21d3ec5b21e45e48066ab97c362a84e8d4e7811e6f1bc409e78b`. The artifact contains 30 attempt directories, a non-empty `tcp-packets.tsv` (1,119,513 bytes; 11,518 packet metadata rows), no retained PCAP, and a machine-readable summary with zero integrity errors. tcpdump reported 11,518 packets captured, 13,529 received by filter, and zero kernel drops. The TSV SHA-256 is `7de2db7c2d614577cf49f0925fbae6eca72e2bb9a99cc49e621b9300540bbb22`.

| First chunk | Valid reports | Incomplete / barrier timeouts | Backend payload observed | Client payload observed | Both paths observed |
|---|---:|---:|---:|---:|---:|
| 8 KiB | 26/30 | 4 | 29/30 | 29/30 | 29/30 |
| 16 KiB | 23/30 | 7 | 30/30 | 30/30 | 30/30 |
| 24 KiB | 26/30 | 4 | 30/30 | 30/30 | 30/30 |
| 32 KiB | 30/30 | 0 | 30/30 | 30/30 | 30/30 |

Clock alignment: 120 samples; minimum 1.038 ms, median 1.327 ms, maximum 2.94 ms. Packet counts remain interface observations, not unique wire-packet counts. The data supports comparing observed backend and client TCP payload paths in this fixture, but does not reveal Varnish internal buffering/waiter state or establish a product defect. The `runner_body_bytes_observed` summary field is an event-derived observation count and must not be described as literal byte volume.

All Phase 14 completion gates are satisfied. Earlier failed extraction runs remain preserved in the audit trail; they are superseded for phase completion by this successful, inspected artifact.
