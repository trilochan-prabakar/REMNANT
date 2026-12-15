# Varnish T2 Client-First-Chunk Diagnostic — 2026-12-11

**Disposition:** bounded diagnostic completed; original 8 KiB T2 schedules remain intermittently invalid; root cause unresolved. Five additive T2 size-diagnostic cells produced complete five-trial reports in the final run.

## Reproduction and evidence

- Pinned proxy: Varnish 9.1.0, image digest `varnish@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff`.
- Final workflow: [Phase 7 Cross-Proxy E10 run #74](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48736433949).
- Source revision: `2d6c23d73cf091c79cb9d1b0e22d5b0f51701649`.
- Artifact: `remnant-v5-phase-7-cross-proxy-e10`, ID `16496971793`, 434,771 bytes.
- Artifact SHA-256: `07f1a4c681005509c32d438174a0baf9f1f5183a3b1b2f5a4d53212d74a26b61`.
- The artifact includes scenario snapshots, provenance manifests, recipient reports, runner/origin JSONL, raw Varnish VSL, Compose logs and image references.

## Diagnostic matrix

| T2 scenario | First origin chunk | Latest run #74 | Valid recipient rows | Notes |
|---|---:|---|---:|---|
| Original mixed E10 | ~8 KiB | Invalid; runner exit 1 | 0 | Client first-body-chunk barrier timeout; no analysis report. |
| Original all-ineligible E10 | ~8 KiB | Invalid; runner exit 1 | 0 | Same declared barrier timeout; no analysis report. |
| Mixed E10, fetch_chunksize override | ~8 KiB; Varnish fetch_chunksize=4 KiB | Invalid | 0 | Both mixed and all-ineligible 8 KiB arms still timed out; changing fetch_chunksize did not resolve the issue. |
| Mixed E10, 16 KiB | ~16 KiB | Valid, 5/5 trials | 15 | Same-tenant follower 5/5 correct_reuse; cross-tenant follower 5/5 unauthorized_reuse; leader inconclusive. An earlier independent run timed out on its first trial, demonstrating intermittency. |
| Mixed E10, 24 KiB | ~24 KiB | Valid, 5/5 trials | 15 | Same recipient outcome pattern. An earlier all-ineligible 24 KiB attempt timed out, then passed in run #74. |
| All-ineligible E10, 24 KiB | ~24 KiB | Valid, 5/5 trials | 15 | 10/10 ineligible follower rows unauthorized_reuse; five leader rows inconclusive. |
| Mixed E10, 32 KiB | ~32 KiB | Valid, 5/5 trials | 15 | Same recipient outcome pattern. |
| All-ineligible E10, 32 KiB | ~32 KiB | Valid, 5/5 trials | 15 | 10/10 ineligible follower rows unauthorized_reuse; five leader rows inconclusive. |

The five valid additive diagnostic cells comprise **25 valid independent trials and 75 valid recipient rows**. All 75 rows were classified valid by the deterministic oracle. The 25 leader rows are intentionally inconclusive and are not follower pass/fail outcomes.

A separate earlier workflow, [run #62](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48734073708), also completed the mixed 32 KiB T2 cell in 5/5 valid trials (15 valid recipient rows). This is an independent replication of the mixed 32 KiB result; it is not included in the 25-trial/75-row count for the five cells in run #74. Including that replication, the additive diagnostic evidence comprises 30 valid trials and 90 valid recipient rows.

## What the traces establish

1. In failed 8 KiB attempts, the origin event log records `origin_headers_flushed` followed almost immediately by `origin_chunk_sent`. The runner records response headers but no client-visible first body chunk before its five-second barrier expires.
2. On cleanup, the runner aborts the origin experiment. Varnish VSL then records `Fetch_Body 3 length stream`, `FetchError straight insufficient bytes`, and a backend byte count equal to the first chunk rather than the declared complete Content-Length. This VSL fetch error follows the runner timeout and origin abort; it is not evidence that the origin failed to write the first chunk.
3. Varnish VSL shows the fetch body mode as `length stream` in both successful and failed traces. The captured VSL does not expose a definitive reason why client delivery stalls in only some transactions.
4. Setting `fetch_chunksize=4k` did not eliminate the 8 KiB barrier failures.
5. The 16/24 KiB arms have passed in run #74 but have also failed in earlier independent attempts. The 24 KiB all-ineligible arm likewise failed once and passed later. Therefore the data does **not** establish a deterministic minimum first-chunk size or a size-only root cause. The 32 KiB mixed and all-ineligible arms each completed five of five trials in run #74, but five repetitions are still pilot evidence.

## Interpretation and acceptance

- The original 8 KiB T2 scenarios remain invalid/partial and must not be included in valid recipient or trial counts.
- The five additive 16/24/32 KiB diagnostic cells are valid five-repetition pilot cells and can be reported separately from the original frozen E10 scenarios.
- For the mixed cohort, the tested Varnish configuration produced 5/5 correct same-tenant reuse and 5/5 unauthorized cross-tenant reuse in each valid size cell.
- For the all-ineligible cohort, both followers were classified unauthorized_reuse in all five trials for the valid 24 and 32 KiB cells.
- These are configuration-specific recipient outcomes. Shared origin IDs and VSL request/backend links do not prove internal waiter attachment.
- Do not increase the five-second barrier timeout, relax acceptance, or call the original 8 KiB cells valid.
- Do not claim a Varnish product defect or a confirmed buffering threshold. The underlying intermittent client-delivery stall remains unresolved.

**P7.3 status:** bounded diagnosis and evidence capture complete, with root cause unresolved. The additive 16/24/32 KiB T2 pilot cells provide valid evidence for further research; the original 8 KiB T2 cells and broader confirmatory T2 matrix remain open.


## Direct-origin bypass control — 2026-12-15

**Workflow:** [Phase 7 Cross-Proxy E10 run #84](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49473380569)  
**Source revision:** `e1759443d89a0d30b2c6fc4dea0bd4295d0c0022`  
**Artifact:** `remnant-v5-phase-7-cross-proxy-e10`, ID `16847843614`, 420,029 bytes.  
**Artifact SHA-256:** `a0c33bff098e37c2892625953d4148a1f99b24d1a5d72fdb0c9c1303813d16a9`.

A new control exposed the Go origin's data port directly on the workflow runner and sent the same original 8 KiB T2 scenarios to `http://127.0.0.1:8088`, bypassing Varnish. The origin control interface remained available separately on port 8189. The origin image was explicitly tagged for provenance inspection; both scenario runs produced provenance manifests, runner JSONL, origin JSONL, recipient results and deterministic analysis reports.

| Direct-origin control | Trials | Valid recipient rows | Oracle outcomes |
|---|---:|---:|---|
| Mixed eligibility T2 | 5/5 | 15 | 5 same-tenant `correct_fallback`; 5 cross-tenant `correct_partition`; 5 leaders `inconclusive`. |
| All-ineligible T2 | 5/5 | 15 | 10 cross-tenant follower rows `correct_partition`; 5 leaders `inconclusive`. |

All 30 recipient rows were marked valid. Every response completed with HTTP 200, a complete body and no runner error. All 30 first-body-chunk measurements were 0–1 ms; all 30 origin request IDs were distinct. This is expected for a direct-origin bypass control: it does not demonstrate cache reuse or follower attachment. It demonstrates that the runner's T2 first-chunk barrier and the origin's staged response can complete when the Varnish hop is absent.

In the same run #84, the original Varnish 8 KiB mixed/all-ineligible cells and the Varnish 4 KiB `fetch_chunksize` diagnostic still timed out. The 16/24 KiB Varnish diagnostic cells also timed out in this run, while the mixed and all-ineligible 32 KiB cells produced valid reports. This reinforces the intermittent, non-monotonic nature of the Varnish-path result; it does not establish a payload-size threshold.

**Updated diagnosis:** the runner/origin pair can complete both T2 schedules directly, so a general runner barrier defect or inability of the origin to emit the first chunk is no longer the leading explanation. The failure is narrowed to the Varnish path or its interaction with the current topology/test harness. The exact mechanism remains unresolved. Do not claim a Varnish product defect, fixed buffering threshold, or native waiter attachment.

The direct-origin control adds 10 valid trials and 30 recipient rows to the audited evidence ledger, but it is a bypass/control stratum and must not be counted as a Varnish result. The cumulative ledger is now **480 valid trials and 1,440 valid recipient rows** across 14 valid five-trial proxy pilot cell-runs, four 100-trial Varnish T1 confirmatory cells, and two five-trial direct-origin controls. Partial/invalid Varnish T2 trials remain excluded.


## Varnish delivery-time streaming-state inspection — 2026-12-15

**Workflow:** [Phase 7 Cross-Proxy E10 run #94](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49475378151)  
**Source revision:** `72e7e97e8ebbef740cf5aa8b051538954f2fc52e`  
**Artifact:** ID `16850130036`, 469,487 bytes.  
**Artifact SHA-256:** `6d63e2283e69cf8a387bed382807295d2bc01d5044192537688314e2ec59d374`.

A diagnostic-only VCL explicitly set `beresp.do_stream = true` and emitted `X-Remnant-Diag-Streaming` from the delivery-time `resp.is_streaming` value. The Varnish 9.1.0 container loaded the diagnostic VCL successfully. The captured VSL contained 26 response instances with `X-Remnant-Diag-Streaming: true` and no observed `false` value. The two original 8 KiB Varnish T2 schedule attempts in this diagnostic still timed out at the client-visible first-body-chunk barrier; the VSL captured two `FetchError straight insufficient bytes` records. The mixed 32 KiB diagnostic completed 5/5 trials and all 15 recipient rows were valid.

**Interpretation:** the Varnish delivery path reports streaming enabled for the observed responses. Therefore, the current evidence does not support the simple explanation that `beresp.do_stream` was disabled. Explicitly setting it to true did not remove the 8 KiB timeout. This does not prove that streaming is functioning correctly end-to-end, nor does it identify why the client receives no first body chunk before the gate timeout.

Run #94 also repeated the direct-origin bypass controls (both 5/5, 30 valid rows), the Varnish mixed/all-ineligible 32 KiB controls (both 5/5), and the mixed 32 KiB streaming-state control (5/5). The workflow artifact contains 11 valid analysis reports (55 trials/165 rows) across Varnish T1, Varnish T2 diagnostics, direct-origin controls, and ATS T1/T2 controls. These are additional repetitions and remain separate by proxy and scenario.

**Updated inference:** the runner/origin pair passes without Varnish; Varnish reports `resp.is_streaming=true`; and the original 8 KiB client-visible barrier still times out. The unresolved gap is now specifically between Varnish's streaming-enabled response state and the client-observed first body chunk under the gated response setup. Investigate delivery buffering, socket writes/flush behavior, and the exact backend/client transaction timing next. Do not infer a Varnish product defect.

The curated cumulative ledger increases by the 55 valid reports in run #94: **535 valid trials and 1,605 valid recipient rows** across the prior audited strata plus this run's additional repetitions. Invalid/partial Varnish T2 runs remain excluded.


## TCP-level backend-to-client delivery trace — 2026-12-15

**Workflow:** [Phase 7 Cross-Proxy E10 run #99](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49476661773)  
**Source revision:** `913db3f1be8efa2e8a9ded5a9fdfea83b3aec941`  
**Artifact:** ID `16849937552`, 681,263 bytes; SHA-256 `ddb3b85409ae954fbfd490a9813c7be50695af2bb723e9777772e29ee3128d93`.  
**Packet capture:** `varnish-t2-tcp-delivery/host-traffic.pcap`, SHA-256 `de4136e4f5d7df5db479f06f7a094c6e45a0b2c91e16ca855abfd04a6dd4b0f7`; decoded packet listing SHA-256 `e55a46137e7ed30dd201de0acc16e233885586cbb2a8b619d53c19048ff0e98b`.

The capture covers the host loopback client-to-Varnish port 8084 and the Docker bridge connection between Varnish (`172.19.0.3`) and the Go origin (`172.19.0.2:8088`). The relevant failed case is mixed-eligibility 8 KiB T2, trial 2:

- Runner event log: leader request dispatched at `06:10:39.015538Z`; HTTP 200 headers observed at `06:10:39.016963Z`; no body chunk event followed. At `06:10:44.032022Z`, the first-body-chunk barrier timed out. The request ended with `body_bytes: 0` after approximately 5,018 ms.
- Client-side TCP flow: Varnish sent 433 bytes to the client after the request, consistent with the response-header-only segment observed in the capture. No subsequent payload was sent on that client flow before it was closed at approximately `06:10:44.033Z`.
- Backend-side TCP flow on the reused Varnish-origin connection: the origin sent a 296-byte response segment followed by body segments of 4,096, 4,096 and 75 bytes. Varnish acknowledged the body bytes. The full origin response was therefore present on the Varnish-facing side of the connection, but was not forwarded as body data on the corresponding client flow during the observation window.

This is materially stronger than the earlier inference from the VSL and streaming flag alone. It directly localizes the observed stall to the Varnish-side backend-response-to-client-delivery path for this transaction. It is not merely an origin first-chunk delay, and it is not a runner read failure after bytes reached the client socket: the packet capture itself shows no body payload sent on that client connection. The same capture also contains successful Varnish transactions where body payload was forwarded, confirming that the behavior is intermittent.

**Revised working diagnosis:** in the failed 8 KiB mixed T2 transaction, the backend response body reaches Varnish and is TCP-acknowledged, while Varnish sends response headers but no body payload to the client before the runner timeout. The precise internal Varnish cause is still not identified (for example, the capture alone cannot distinguish a Varnish transaction/state issue from a delivery/flush/buffering path issue). Do not claim a Varnish product defect or a proven root cause. Next diagnostic should correlate the exact backend transaction and client transaction IDs in VSL with the packet-capture 5-tuple and response byte counts, then isolate the VCL/transaction state responsible.

Run #99 contains 16 valid analysis reports (80 five-recipient trials/240 rows) across the separately tracked Varnish, direct-origin, diagnostic and ATS strata. The failed mixed 8 KiB T2 trial is partial and remains excluded from the valid-trial ledger. The curated cumulative ledger therefore increases from 535 to **615 valid trials and 1,845 valid recipient rows**. This total counts only the 16 valid reports in run #99 as additions; the partial mixed 8 KiB trial is not counted.
