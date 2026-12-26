# Varnish T2 Client-First-Chunk Diagnostic — 2026-12-11

**Disposition:** bounded diagnostic completed; original 8 KiB T2 schedules are intermittent: some complete reports exist, while other attempts fail at the client first-chunk barrier; root cause unresolved. Five additive T2 size-diagnostic cells produced complete five-trial reports in the final run.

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

- The original 8 KiB T2 scenarios are intermittent: include a run only when it produces a complete deterministic analysis report; exclude partial/invalid attempts.
- The five additive 16/24/32 KiB diagnostic cells are valid five-repetition pilot cells and can be reported separately from the original frozen E10 scenarios.
- For the mixed cohort, the tested Varnish configuration produced 5/5 correct same-tenant reuse and 5/5 unauthorized cross-tenant reuse in each valid size cell.
- For the all-ineligible cohort, both followers were classified unauthorized_reuse in all five trials for the valid 24 and 32 KiB cells.
- These are configuration-specific recipient outcomes. Shared origin IDs and VSL request/backend links do not prove internal waiter attachment.
- Do not increase the five-second barrier timeout or relax acceptance. Do not label the original 8 KiB scenario globally valid or invalid; classify each run from its complete analysis report.
- Do not claim a Varnish product defect or a confirmed buffering threshold. The underlying intermittent client-delivery stall remains unresolved.

**P7.3 status:** bounded diagnosis and evidence capture complete, with root cause unresolved. The additive 16/24/32 KiB T2 pilot cells provide valid evidence for further research; the original 8 KiB T2 behavior remains intermittent and the broader confirmatory T2 matrix remains open.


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

The two direct-origin bypass controls add 10 valid trials and 30 recipient rows as a separate control stratum; they are not Varnish results. Partial/invalid Varnish T2 attempts remain excluded from valid counts.


## Varnish delivery-time streaming-state inspection — 2026-12-15

**Workflow:** [Phase 7 Cross-Proxy E10 run #94](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49475378151)  
**Source revision:** `72e7e97e8ebbef740cf5aa8b051538954f2fc52e`  
**Artifact:** ID `16850130036`, 469,487 bytes.  
**Artifact SHA-256:** `6d63e2283e69cf8a387bed382807295d2bc01d5044192537688314e2ec59d374`.

A diagnostic-only VCL explicitly set `beresp.do_stream = true` and emitted `X-Remnant-Diag-Streaming` from the delivery-time `resp.is_streaming` value. The Varnish 9.1.0 container loaded the diagnostic VCL successfully. The captured VSL contained 26 response instances with `X-Remnant-Diag-Streaming: true` and no observed `false` value. The two original 8 KiB Varnish T2 schedule attempts in this diagnostic still timed out at the client-visible first-body-chunk barrier; the VSL captured two `FetchError straight insufficient bytes` records. The mixed 32 KiB diagnostic completed 5/5 trials and all 15 recipient rows were valid.

**Interpretation:** the Varnish delivery path reports streaming enabled for the observed responses. Therefore, the current evidence does not support the simple explanation that `beresp.do_stream` was disabled. Explicitly setting it to true did not remove the 8 KiB timeout. This does not prove that streaming is functioning correctly end-to-end, nor does it identify why the client receives no first body chunk before the gate timeout.

Run #94 also repeated the direct-origin bypass controls (both 5/5, 30 valid rows), the Varnish mixed/all-ineligible 32 KiB controls (both 5/5), and the mixed 32 KiB streaming-state control (5/5). The workflow artifact contains 11 valid analysis reports (55 trials/165 rows) across Varnish T1, Varnish T2 diagnostics, direct-origin controls, and ATS T1/T2 controls. These are additional repetitions and remain separate by proxy and scenario.

**Updated inference:** the runner/origin pair passes without Varnish; Varnish reports `resp.is_streaming=true`; and the original 8 KiB client-visible barrier still times out. The unresolved gap is now specifically between Varnish's streaming-enabled response state and the client-observed first body chunk under the gated response setup. Investigate delivery buffering, socket writes/flush behavior, and the exact backend/client transaction timing next. Do not infer a Varnish product defect.

Run #94 added 11 valid reports (55 trials/165 rows). The corrected cumulative ledger, after incorporating all archived runs through #121, is **840 valid trials and 2,520 valid recipient rows across 92 valid analysis reports**. Invalid/partial Varnish T2 attempts remain excluded.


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


## Backend-connection-close diagnostic with correlated VSL/TCP — 2026-12-15

**Workflow:** [Phase 7 Cross-Proxy E10 run #110](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49478035806)  
**Source revision:** `7ab490e09b5eec47521427cc82f335fe6e922ca2`  
**Artifact:** ID `16848899531`, 808,069 bytes; SHA-256 `90de43612adb5becd2645d2c77142ec5ce92843ad07ada502b60e866696aab8f`.  
**Backend-close packet capture:** `varnish-t2-backend-close/host-traffic.pcap`, SHA-256 `6acb303eec7468edd1f0ab927c36df1d61a25164e7535211c39b1efcd91efec0`.  
**Correlated VSL:** `varnish-t2-backend-close/varnishlog.raw.txt`, SHA-256 `7501d4571bcd33e817ac11b9b29246f99db20b5ba00aeaf7f2f8b667ab23d83e`.

The diagnostic VCL adds `Connection: close` to each backend fetch, forcing a fresh origin TCP connection. VSL confirms `BackendOpen ... connect`, the request header `Connection: close`, `Fetch_Body ... length stream`, and `BackendClose ... close RESP_CLOSE`.

- **Mixed 8 KiB T2:** 5/5 valid trials, 15/15 recipient rows. Each leader crossed the client first-chunk barrier in roughly 1–2 ms; same-tenant and cross-tenant followers completed. VSL request IDs correlate to runner events and show separate backend connections closed after each response.
- **Mixed 32 KiB T2:** 5/5 valid trials, 15/15 recipient rows.
- **All-ineligible 8 KiB T2:** trials 1–2 completed, but trial 3 failed the first-chunk barrier. Runner trial 3 recorded HTTP 200 headers at `06:20:59.370063Z`, no body before the five-second gate, then 8,264 body bytes only at `06:21:04.388885Z`, after the timeout. The origin event log shows it sent the 8,264-byte first chunk at `06:20:59.369650Z` and waited for the next chunk gate. The same VSL transaction records `Fetch_Body ... length stream`, then `FetchError straight insufficient bytes` and `BereqAcct ... 8264`; the packet capture shows those 8,264 bytes arriving at the client only at the timeout boundary.
- The ordinary Varnish E10 mixed 8 KiB T2 cell in the same run also passed 5/5, confirming that the original intermittent result can pass on a repeat without the backend-close override.

**Interpretation:** forcing backend connection close coincided with a clean 5/5 mixed 8 KiB T2 result, but it did not eliminate the all-ineligible stall. The same run's ordinary mixed cell also passed, so the result does not isolate backend keep-alive as the cause. The all-ineligible trial 3 reproduces the more informative sequence: origin emits the gated first segment; Varnish reports streaming mode; the client receives no body until after the runner's five-second deadline; VSL reports an incomplete backend fetch after cancellation. The precise Varnish/origin-gate interaction remains unresolved.

Run #110 contains 17 valid analysis reports (85 trials/255 recipient rows) across separately tracked strata. The partial all-ineligible 8 KiB backend-close cell is excluded. The curated cumulative ledger increases from 615 to **700 valid trials and 2,100 valid recipient rows**.


## Client-connection-close diagnostic with correlated VSL/TCP — 2026-12-15

**Workflow:** [Phase 7 Cross-Proxy E10 run #121](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49479487225)  
**Source revision:** `905ab24b1eede321abef4dbd750ba8cce4807ae1`  
**Artifact:** ID `16852085101`, 1,006,481 bytes; SHA-256 `3b157fc026c0257af9adb5d81dc94949fc8afb57f6cb404ed4676567e2ea72b9`.  
**Client-close packet capture:** `varnish-t2-client-close/host-traffic.pcap`, SHA-256 `b2fc8201417ce648b8e210662b9d07914d6b0fd66937e74cd923fe8b7f0bac9e`.  
**Client-close VSL:** `varnish-t2-client-close/varnishlog.raw.txt`, SHA-256 `301f529c376cdb5da4dc81f29a5f5425200bb7978ae7226c411d7135054503f8`.

The diagnostic VCL adds `Connection: close` to every client response while retaining the normal backend connection behavior and `beresp.do_stream=true`. This isolates client-side connection reuse from the backend-close diagnostic.

- **All-ineligible 8 KiB T2:** 5/5 valid trials, 15/15 rows. Each leader crossed the first-chunk barrier promptly and both cross-tenant followers completed. However, the oracle classified all 10 follower results as `unauthorized_reuse`; client keep-alive removal did not make the cache behavior tenant-safe.
- **Mixed 32 KiB T2:** 5/5 valid trials, 15/15 rows; 5 same-tenant `correct_reuse`, 5 cross-tenant `unauthorized_reuse`, 5 leaders inconclusive.
- **Mixed 8 KiB T2:** trial 1 failed the first-chunk barrier. Runner observed HTTP 200 headers, no body until the five-second deadline, then 8,267 bytes arrived after the timeout. VSL records `Fetch_Body ... length stream`, `FetchError straight insufficient bytes`, and `BereqAcct` with 8,267 body bytes against an 8,453-byte Content-Length.
- In the ordinary Varnish E10 arm of the same run, both mixed and all-ineligible 8 KiB T2 reports were valid. Thus the client-close override is not a general fix and may itself change the timing of the mixed schedule.

**Interpretation:** client-side keep-alive is not established as the root cause. Disabling it allows the all-ineligible 8 KiB schedule to complete in this run, but that completion exposes unauthorized cross-tenant reuse in every follower row. The mixed 8 KiB arm still reproduces the delayed first-chunk failure, while the ordinary Varnish arm passes. This remains a timing-sensitive interaction; no universal connection-reuse fix is claimed.

Run #121 contains 20 valid analysis reports (100 trials/300 recipient rows) across separately tracked strata. The failed mixed 8 KiB client-close cell is partial and excluded. The curated cumulative ledger increases from 700 to **800 valid trials and 2,400 valid recipient rows**.


## TCP packet-level delivery proof and connection-reuse isolation — 2026-12-15

### Run #99: packet-level comparison of a passing and failing 8 KiB trial

**Workflow:** [run #99](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49476661773)  
**Source revision:** `913db3f1be8efa2e8a9ded5a9fdfea83b3aec941`  
**Artifact:** ID `16849937552`, 681,263 bytes; SHA-256 `ddb3b85409ae954fbfd490a9813c7be50695af2bb723e9777772e29ee3128d93`.

The host PCAP captured both the Varnish-to-origin backend socket (TCP/8088 inside the Docker bridge) and the runner-to-Varnish client socket (host TCP/8084). The mixed 8 KiB scenario provides a particularly useful pair:

- **Trial 1 passed the barrier.** Origin sent the 8,267-byte first body chunk to Varnish; approximately 0.28 ms later Varnish sent 8,706 bytes on the client socket (response headers plus the first body chunk). The runner recorded its first response chunk and released the T2 followers.
- **Trial 2 failed the barrier.** Origin again sent the complete 8,267-byte first chunk to Varnish. Varnish then sent only 433 bytes of response headers to the client connection and sent no body bytes on that connection before the runner's five-second timeout. The runner recorded `body_bytes: 0`; cleanup then caused the origin to cancel its later chunks.

The two requests used the same persistent client TCP connection and the same persistent Varnish-to-origin backend TCP connection. This is a correlation in the captured pair, not proof that connection reuse caused the failure. The decisive packet-level observation is that the backend first chunk reached Varnish, but the corresponding failed transaction did not deliver body bytes on the client-facing socket.

The same run also produced a complete five-trial all-ineligible 8 KiB report in its TCP-diagnostic arm. Thus the original 8 KiB scenarios are not uniformly invalid: some runs complete, while other runs stop at the first-body-chunk barrier.

### Runs #110 and #121: isolate backend and client keep-alive

**Run #110:** [workflow](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49478035806), source revision `7ab490e09b5eec47521427cc82f335fe6e922ca2`, artifact ID `16848899531`, SHA-256 `90de43612adb5becd2645d2c77142ec5ce92843ad07ada502b60e866696aab8f`.

- A VCL arm set `bereq.http.Connection = "close"`. VSL recorded 15 backend requests with `Connection: close` and 15 backend close events.
- Mixed 8 KiB T2 completed 5/5 trials in this run.
- All-ineligible 8 KiB T2 failed at trial 3 after two complete trials; no deterministic report was produced for that scenario.
- Mixed 32 KiB T2 completed 5/5.

**Run #121:** [workflow](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49479487225), source revision `905ab24b1eede321abef4dbd750ba8cce4807ae1`, artifact ID `16852085101`, SHA-256 `3b157fc026c0257af9adb5d81dc94949fc8afb57f6cb404ed4676567e2ea72b9`.

- With backend keep-alive disabled, the original mixed 8 KiB T2 did not produce a complete report, while the original all-ineligible 8 KiB T2 completed 5/5.
- With client keep-alive disabled (`Connection: close` delivered to clients), the original mixed 8 KiB T2 again did not produce a complete report, while the original all-ineligible 8 KiB T2 completed 5/5.
- Both 32 KiB mixed controls completed 5/5 in each connection-close arm.
- Run #121 produced 20 valid five-trial analysis reports (100 trials/300 rows) across the Varnish, direct-origin and ATS arms.

**Interpretation:** neither backend keep-alive nor client keep-alive is a reliable single-variable fix. Run #110's mixed 8 KiB success was not reproduced consistently in run #121; the all-ineligible schedule shows the opposite pattern. Connection reuse is therefore not established as the root cause. The packet capture still demonstrates the key failure boundary: in at least one failed transaction Varnish received the backend's first chunk but did not put body bytes on the client-facing socket, despite reporting streaming enabled.

### Corrected cumulative evidence ledger

The earlier 535-trial figure omitted eight valid five-trial reports from run #84. Counting the archived valid analysis reports by workflow run gives:

| Evidence tranche | Valid reports | Trials | Recipient rows |
|---|---:|---:|---:|
| Initial audited pilot and four 100-trial Varnish T1 confirmatory cells | 18 | 470 | 1,410 |
| Run #84 | 10 | 50 | 150 |
| Run #94 | 11 | 55 | 165 |
| Run #99 | 16 | 80 | 240 |
| Run #110 | 17 | 85 | 255 |
| Run #121 | 20 | 100 | 300 |
| **Total** | **92** | **840** | **2,520** |

Every row counted above came from a completed deterministic analysis report and was marked valid. Partial/invalid schedule attempts are excluded. Repeated runs are counted as independent run evidence and remain stratified by proxy, scenario, and diagnostic arm; the total is not a claim of 840 unique parameter combinations.

**Current diagnosis:** the intermittent first-body delivery gap is inside the Varnish forwarding/delivery path under this gated workload: origin writes the first chunk, Varnish receives it, Varnish marks the response streaming, but on some transactions no response body bytes are written to the client before timeout. The exact internal mechanism remains unresolved. No product defect or universal buffering threshold is asserted.


## Pass-through (cache-bypass) streaming control — 2026-12-15

**Workflow:** [Phase 7 Cross-Proxy E10 run #141](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49482154790)  
**Source revision:** `432c290bcd60e13a53d43f228d7c0d4c64717d7f`  
**Artifact:** ID `16852079253`, 675,350 bytes; SHA-256 `f59b2f8997aac479eba2deb18ff98dbb293052b7f7535c424da7a91daa6af699`.  
**Pass-through TCP capture:** `varnish-t2-pass-through/host-traffic.pcap`, SHA-256 `97cf94393920557d7523f082f6f3988dc5968ab08acafae8e21f36e856e23762`.  
**Pass-through VSL:** `varnish-t2-pass-through/varnishlog.raw.txt`, SHA-256 `76c44f159e0a51db92bf826133b26bf98738a8c65e5446dc20ec0a26ee95273f`.

This diagnostic VCL removes Authorization after recording only a boolean marker, then unconditionally returns `pass` from `vcl_recv`. It bypasses cache lookup/object storage and request collapsing while retaining the Varnish backend fetch and client-delivery path. VSL confirms `VCL_return pass`, transient storage, and `Fetch_Body ... length stream`.

- Mixed 8 KiB T2 trial 1 timed out at the first-client-chunk barrier. Runner observed HTTP 200 headers, then 8,267 bytes only after the five-second deadline. VSL records `FetchError straight insufficient bytes`, `BereqAcct` body bytes 8,267 against Content-Length 8,453, and a client `Resp` timestamp of about 5.016 seconds.
- All-ineligible 8 KiB T2 trial 1 passed the first-chunk barrier and completed all recipients; trial 2 then timed out with 8,264 bytes arriving after the five-second deadline. The schedule therefore remained partial and has no valid analysis report.
- No pass-through analysis report is counted. The ordinary Varnish, backend-close, client-close and other independent reports in this workflow produced nine valid five-trial reports (45 trials/135 rows).
- The workflow later failed in the isolated `varnishtest` step because its test process could not locate `varnishd`; the pass-through evidence was already archived. The varnishtest environment failure is not a proxy experiment result.

**Interpretation:** the same first-chunk stall reproduces with Varnish in explicit pass-through mode, where cache lookup, object storage and collapsed-request waiting are bypassed. This narrows the cause below the cache object/coalescing path, to Varnish's backend-response/client-delivery path or its interaction with the origin gate. The successful all-ineligible trial demonstrates that the pass-through path can stream; the intermittent mixed/all-ineligible failures show it is not deterministic. This is not a claim of a Varnish product defect.

The corrected pre-run #141 ledger was 840 valid trials/2,520 rows across 92 reports. Run #141 adds nine valid five-trial reports (45 trials/135 rows), bringing the cumulative ledger to **885 valid trials and 2,655 valid recipient rows across 101 valid analysis reports**. Partial pass-through T2 schedules are excluded. Partial pass-through T2 schedules are excluded.


## Keep-alive isolation and full-first-chunk VTC control — 2026-12-15

### Run #150: additional isolation arms

**Workflow:** [Phase 7 Cross-Proxy E10 run #150](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49483322742)  
**Source revision:** `e8798bc57c64095da06585e160b13a87adfd9f14`  
**Artifact ID:** `16851904268`, 860,361 bytes.  
**Artifact SHA-256:** `1ce647d6606ba5000dd86ca3b5848fceb6da9f9fae1edbdcc15ee0c41495a18d`.

Run #150 added backend-keep-alive-close, client-keep-alive-close, cache-bypass/pass-through and an isolated `varnishtest` reproducer. It produced 15 valid five-trial analysis reports (75 trials/225 rows); incomplete schedules are not included in those totals.

- Backend-close arm: mixed 8 KiB T2 completed 5/5; all-ineligible 8 KiB T2 remained partial; mixed 32 KiB T2 completed 5/5.
- Client-close arm: mixed 32 KiB T2 completed 5/5; mixed and all-ineligible 8 KiB T2 remained partial.
- Pass-through arm: both original 8 KiB T2 schedules remained partial.
- Direct-origin bypass and ATS T1/T2 controls completed and produced valid reports.
- The first isolated VTC test passed, but it only required `recv 1` before releasing the remaining body. That was too weak to reproduce the actual 8 KiB barrier and was strengthened for run #153.

### Run #153: full 8 KiB VTC assertion

**Workflow:** [Phase 7 Cross-Proxy E10 run #153](https://github.com/trilochan-prabakar/REMNANT/actions/runs/49504688460)  
**Source revision:** `2d306483fe1446b7bf0b3307dfd2c64b4996e189`  
**Artifact ID:** `16861718236`, 992,143 bytes.  
**Artifact SHA-256:** `0d36f7526ac79dad359ebe5138928a82b2f02ee46ef44398d7327adb4b956a10`.

The VTC reproducer was strengthened to require the complete 8,267-byte first segment (`recv 8267`) before releasing the remaining 186 bytes, then repeat the same sequence for a second response over the same client and backend keep-alive connections. Varnish 9.1.0's `varnishtest` passed this stronger two-response test in 1.113 seconds. The exact test source SHA-256 is `fe7a352f3a07f7976fd147ab77200f4791ff4eaef1dfeb83058201d43302625f`.

This establishes that a minimal Varnish 9.1.0 setup can stream the complete 8,267-byte first segment before the gate and can repeat it across a reused backend connection. It does **not** reproduce the full REMNANT workload: it has no concurrent multi-tenant followers, authorization/eligibility matrix, or full origin-control choreography. It therefore rules against a universal inability to stream an 8 KiB segment on a reused backend connection, but does not explain the intermittent full-harness failures.

Run #153 produced 18 valid five-trial analysis reports (90 trials/270 rows). In the backend-close arm, both mixed and all-ineligible 8 KiB T2 schedules completed 5/5. However, the deterministic oracle still reported 5 `unauthorized_reuse` rows in mixed eligibility and 10 `unauthorized_reuse` rows in all-ineligible (leaders remain inconclusive). Thus, passing the delivery barrier is not equivalent to passing tenant-isolation correctness. The ordinary Varnish 8 KiB arms and the client-close/pass-through 8 KiB arms remained partial; direct-origin and ATS controls completed.

**Updated inference:** backend-close is a useful experimental condition, not a fix: its successful run still exposes cross-tenant reuse. Client-close and pass-through do not reliably resolve the barrier. The full-chunk VTC passing shows the defect is not reproduced by a minimal sequential backend-reuse test. The remaining problem is specific to the full gated REMNANT workload or an interaction absent from the minimal test. Continue separating (1) first-chunk delivery validity from (2) tenant-isolation oracle outcomes.

The cumulative curated evidence ledger before run #150 was 885 valid trials/2,655 rows across 101 reports. Run #150 adds 75/225 across 15 reports; run #153 adds 90/270 across 18 reports. The updated total is **1,050 valid trials and 3,150 valid recipient rows across 134 valid analysis reports**. Partial/invalid schedules remain excluded; repeated reports remain separate strata.
