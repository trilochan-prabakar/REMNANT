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


## Corrective rerun #11 — 2026-12-22

**Execution:** [GitHub Actions run #11](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50991888162)  
**Source revision:** `a9b8cf6ba1200b7482f764ae50fb4c8723004775`

The 120-attempt campaign and capture completed, but the packet extraction again failed with a PCAP permission error. This run used `sudo tshark`; elevated execution did not resolve the read failure. The packet TSV therefore remained unusable, and no packet-path inference is added. This failed correction is retained as a separate processing failure.

## Current workflow repair — 2026-12-22

Commit `540c74fabfaa56417a8f0e590761964c702cff74` repairs the workflow file:

- Removed a duplicated, malformed trailing copy of the final extraction/reconciliation/upload steps.
- Retained unprivileged `tshark` after `chown` transfers the temporary PCAP to the runner account and sets mode 0644.
- Made the TSV delimiter explicit as a tab and enabled quoted field output.
- Made extraction failure fatal and added a non-empty TSV gate before deleting the temporary PCAP.
- Kept raw PCAP excluded from uploaded artifacts.

The runner-user approach is a hypothesis-driven correction; it has not yet been validated by a successful Phase 14 run. The exact cause of the earlier permission failure is not claimed as established. The workflow is now awaiting execution and artifact review. Phase 14 remains incomplete.


## Corrected workflow run #16 — 2026-12-22

**Execution:** [GitHub Actions run #16](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51078470724)  
**Source revision:** `540c74fabfaa56417a8f0e590761964c702cff74`  
**Artifact:** [Phase 14 run #16 evidence](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51078470724/artifacts/17555242792)  
**Artifact ID:** `17555242792`; ZIP SHA-256: `35e8315b0a84a88dd1fb9424974fe32864398a7a01151d8d81ad2596921457ee`.

Runner/oracle tests and all four scenario validations passed. The 120 scheduled attempts ran and their attempt evidence was uploaded. The extraction step still failed: after `chown` and mode 0644, `ls -l` showed the PCAP as runner-owned and readable, but `tshark` still reported that it did not have permission to read the workspace path. Reconciliation correctly rejected the empty TSV. This run provides no packet-path evidence.

The runner/oracle campaign outcomes were:
- 8 KiB: 6 valid, 24 incomplete/barrier timeouts.
- 16 KiB: 23 valid, 7 incomplete/barrier timeouts.
- 24 KiB: 26 valid, 4 incomplete/barrier timeouts.
- 32 KiB: 30 valid, 0 incomplete/barrier timeouts.

The capture file was 1,059,944 bytes before cleanup. The artifact contains no usable packet metadata; zero packet observations in the summary mean missing metadata, not absence of network payload.

### Follow-up extraction correction

Commit `6ab12e75c6a8a2a5d2088af3baeca87f4da100b3` stages the temporary PCAP at `/tmp/remnant-phase14-host-traffic.pcap` using `sudo install` with explicit runner ownership and mode, logs path permissions with `namei`/ `stat`, checks runner readability, and then invokes tshark against the staged path. This isolates the next test from the repository-workspace path. It is a diagnostic correction, not yet validated; Phase 14 remains incomplete.



## Successful corrective execution — 2026-12-22 (run #25)

**Execution:** [GitHub Actions run #25](https://github.com/trilochan-prabakar/REMNANT/actions/runs/51088385451)  
**Source revision:** a5913ea9d06cd7f647349fe4bf0cbec63e8827ff  
**Artifact ID:** 17561345592  
**Artifact ZIP SHA-256:** 83b73573fecd21d3ec5b21e45e48066ab97c362a84e8d4e7811e6f1bc409e78b

All ten workflow steps passed. The campaign executed all 120 scheduled attempts in 30 balanced-order blocks; reconciliation and artifact upload passed. The downloaded artifact was independently inspected:

- 953 files; 30 attempt directories.
- tcp-packets.tsv present, 1,119,513 bytes and 11,518 packet metadata rows (plus header).
- No raw PCAP retained.
- Machine-readable summary reports metadata_present=true and zero integrity errors.
- tcpdump: 11,518 packets captured, 13,529 received by filter, zero dropped by kernel.
- TSV SHA-256: 7de2db7c2d614577cf49f0925fbae6eca72e2bb9a99cc49e621b9300540bbb22.
- Clock alignment: 120 samples; min 1.038 ms, median 1.327 ms, max 2.94 ms.

| First chunk | Valid reports | Incomplete / barrier timeouts | Backend payload observed | Client payload observed | Both paths observed |
|---|---:|---:|---:|---:|---:|
| 8 KiB | 26/30 | 4 | 29/30 | 29/30 | 29/30 |
| 16 KiB | 23/30 | 7 | 30/30 | 30/30 | 30/30 |
| 24 KiB | 26/30 | 4 | 30/30 | 30/30 | 30/30 |
| 32 KiB | 30/30 | 0 | 30/30 | 30/30 | 30/30 |

The first 8 KiB attempt had neither backend nor client payload metadata observed within its reconciled interval; this remains an explicit observation, not an assumed absence of all network activity. All other attempts show payload observations on both paths. Capture on the any interface can observe packets more than once; segment counts are observations, not unique wire counts. Packet metadata does not establish Varnish internal buffering, waiter/fetch state, or a product defect. The summary's runner_body_bytes_observed field is event-derived and is not a literal byte count.

**Disposition:** Phase 14 completion gate is satisfied. Earlier extraction failures remain documented and preserved; run #25 is the successful corrective execution and the artifact was inspected.
