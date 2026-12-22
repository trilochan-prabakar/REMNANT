# Phase 14 — TCP trace execution and failure audit

**Execution:** [GitHub Actions run #9](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50989784387)  
**Source revision:** `944550543787eaaa03473f83e67b394c97c3e174`  
**Artifact:** [remnant-v5-phase14-varnish-t2-tcp-trace](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50989784387/artifacts/17518438456)  
**Artifact ID:** `17518438456` · **Size:** 984,047 bytes  
**Artifact ZIP SHA-256:** `63b526091daa209ca806eb418c84edea30fc3938f1c32bd185cecfb5122935ca`

## Verdict

**Phase 14 is not complete.** The controlled campaign ran all 120 scheduled attempts and the capture process recorded packets, but conversion of the temporary PCAP to TSV failed. The failed workflow retained attempt evidence and uploaded the artifact. Packet-path conclusions cannot be drawn from this run.

## Exact failure

The job log records 10,820 packets captured, 12,632 packets received by filter and zero kernel drops. The temporary PCAP was present (1,059,136 bytes). Offline tshark then failed with `You don't have permission to read the file`. The capture step exited 3; reconciliation exited 2 because `tcp-packets.tsv` was empty. Artifact upload succeeded under `if: always()`.

The workflow correction invokes offline `tshark` with elevated privileges because the capture file is created by `sudo tcpdump`. TSV output remains redirected to the runner-owned output file. The temporary PCAP remains deleted before artifact upload.

## Campaign integrity

The artifact contains 30 block directories. Every block contains four execution-order records, one for each frozen scenario; each scenario appears 30 times. The intended four-position Latin-square rotation is present. All 120 schedule directories and runner/origin evidence were preserved.

| First chunk | Valid reports | Incomplete / barrier timeouts | Origin first-chunk flush events |
|---|---:|---:|---:|
| 8 KiB | 6/30 | 24/30 | 30 |
| 16 KiB | 21/30 | 9/30 | 30 |
| 24 KiB | 19/30 | 11/30 | 30 |
| 32 KiB | 30/30 | 0/30 | 30 |
| **Total** | **76/120** | **44/120** | **120** |

These are runner/origin outcomes, not TCP-path observations. Incomplete attempts remain in the denominator and are not replaced.

Runner-dispatch to origin-request-received UTC offset: 120 samples; minimum **0.695 ms**, median **0.888 ms**, maximum **1.880 ms**. This supports close UTC timestamp alignment within this CI run; it does not authorize comparing process-relative monotonic clocks.

## Packet evidence and exclusions

- `tcpdump.log`: 10,820 packets captured; zero kernel drops.
- `tcp-packets.tsv`: **0 bytes**, empty-file SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
- No PCAP is present in the uploaded artifact.
- The artifact has no usable per-packet metadata. The aggregate tcpdump count cannot be split into backend/client observations or attributed to individual attempts.

This run establishes that tcpdump captured traffic during the campaign, but does **not** establish whether first-chunk payload reached Varnish on the backend TCP path or was sent on the client TCP path. It supports no inference about Varnish buffering, waiter state, fetch state or a product defect.

## Corrective action

The follow-up workflow invokes `sudo tshark` to read the root-created PCAP. Rerun the frozen 120-attempt design and preserve this failed run as the first TCP-capture processing failure.

## Interpretation boundary

This is a synthetic no-follower fixture using the pinned Varnish 9.1.0 image and GitHub Actions network topology. It tests delivery-path observability only; it makes no follower eligibility, authorization or internal proxy-state claim.
