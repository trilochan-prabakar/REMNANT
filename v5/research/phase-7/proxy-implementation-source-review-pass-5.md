# REMNANT V5 — Exact-Source Proxy Implementation Review (Pass 5)

**Date:** 2026-12-10  
**Branch:** `research/v5-phase-6-advanced-proxies`  
**PR:** #18 (open, draft, unmerged)  
**Purpose:** Inspect implementation source rather than relying only on product documentation. This report separates exact source observations from adapter/version mapping that still needs confirmation.

## Executive findings

1. **Trickster PCF has a concrete internal client-registration point.** In the v2.2.0 release commit, `ProgressiveCollapseForwarder.AddClient` increments `clientCount` before reading committed chunks and decrements it when that client finishes. The HTTP proxy call path invokes `AddClient` for the collapsed response. A test-only event at that call site is therefore a defensible direct registration signal. It proves registration/entry into the PCF client path, not successful complete delivery; recipient body/status/digest validation remains independently necessary.
2. **ATS 10.2.1 already exposes useful native collapse/retry log fields.** The exact 10.2.1 `LogAccess.cc` implementation derives `cccs` from cache open-write retry counts and the resulting cache-hit code. `crra` reports cache open-read retries. The `cccs=1` signal means a retry eventually hit cache; it is not a direct per-recipient attachment callback. `chm=HIT_RWW` identifies a read-while-writer cache hit, not application-policy correctness or direct stream-registration proof.
3. **Varnish 9.1.0 busy-object source confirms waiting-list behavior.** Requests encountering a busy object are put on the object-head waiting list; wake-up removes and redispatches queued requests. This is internal wait/re-dispatch evidence, not proof that a particular follower received the correct representation. The source examined is the 9.1.0 source listing linked below; a canonical Git tag/commit mapping should still be captured in the environment provenance.
4. **NGINX's cache-lock implementation is polling/waiting, not a streaming follower-registration mechanism.** The inspected `ngx_http_file_cache.c` source checks the shared cache node's `updating` flag, schedules wait callbacks in intervals capped at 500 ms, and returns once the update ends or the lock timeout expires. The source ref used for this code read was `release-1.29.3`; the exact NGINX image/ref used in REMNANT's adapter must be cross-checked before treating this as the experiment's exact build.
5. **Best next engineering action: add ATS native logging fields to the adapter and run a bounded parity/control test.** The source shows this is a low-intrusion instrumentation opportunity. It should not be represented as direct attachment proof.

## 1. Trickster Progressive — v2.2.0

**Release mapping:** Trickster v2.2.0 release workflow commit `7788e6d` (2026-10-26).  
**Inspected source:** [progressive_collapse_forwarder.go at 7788e6d](https://github.com/trickstercache/trickster/blob/7788e6d/pkg/proxy/engines/progressive_collapse_forwarder.go)  
**Related call path:** [collapse.go at 7788e6d](https://github.com/trickstercache/trickster/blob/7788e6d/pkg/proxy/engines/collapse.go) and [httpproxy.go at 7788e6d](https://github.com/trickstercache/trickster/blob/7788e6d/pkg/proxy/engines/httpproxy.go)

Source observations:
- The `ProgressiveCollapseForwarder` interface includes `AddClient(io.Writer)`, `Write`, `IndexRead`, `WaitServerComplete`, and `WaitAllComplete`.
- `AddClient` increments the atomic `clientCount` before entering its read loop. It repeatedly calls `IndexRead`, writes available chunks to the client writer, and increments the read index as chunks are delivered.
- `AddClient` decrements `clientCount` and broadcasts the completion condition after the read loop exits. It returns nil for clean EOF and propagates upstream/client-write errors.
- `Write` commits data in `HTTPBlockSize` chunks. A chunk is made visible by advancing the reader index and broadcasting the read condition after the bytes have been committed.
- The HTTP proxy call paths call `AddClient` on the PCF for a collapsed response.

Evidence interpretation:
- Instrumenting immediately before/at the `AddClient` call is a direct observation that a client entered the PCF fanout path.
- Instrumenting the internal `clientCount.Add(1)` is an even narrower registration event, but changing upstream source solely to emit an event must be assessed for perturbation.
- Neither event alone proves complete or correct delivery. Pair it with per-recipient status, complete-body digest, and error/completion evidence.
- The existing REMNANT homogeneous T2 positive control already used an AddClient registration event and reported matching instrumented/uninstrumented oracle outcomes over five trials per arm. Its latency comparison was descriptive; it did not measure CPU/memory overhead or establish randomized paired equivalence.

## 2. Apache Traffic Server — 10.2.1

**Inspected source:**
- [LogAccess.cc at 10.2.1](https://github.com/apache/trafficserver/blob/10.2.1/src/proxy/logging/LogAccess.cc)
- [Log.cc at 10.2.1](https://github.com/apache/trafficserver/blob/10.2.1/src/proxy/logging/Log.cc)
- [HttpSM.cc at 10.2.1](https://github.com/apache/trafficserver/blob/10.2.1/src/proxy/http/HttpSM.cc)

Source observations:
- `Log.cc` registers `crra` as `cache_read_retry_attempts`, `cwra` as `cache_write_retry_attempts`, and `cccs` as `cache_collapsed_connection_success`.
- `LogAccess::marshal_cache_read_retries` returns `get_cache_open_read_tries()`.
- `LogAccess::marshal_cache_collapsed_connection_success` initializes the result to 0. It sets 1 when there was at least one cache open-write retry and the transaction's final cache result code is one of the relevant TCP cache-hit codes. It sets -1 when the observed open-write retries exceed the configured maximum retry count.
- Therefore `cccs` is a derived transaction-level outcome from retry count plus cache result, not a direct event saying “this follower attached to leader X.”
- The documented `chm` field can report `HIT_RWW`; this is useful to identify read-while-writer cache service, but does not establish which transaction supplied the bytes or whether the representation was application-authorized.
- The exact `HttpSM.cc` source was fetched to anchor the 10.2.1 implementation review; this pass did not yet trace every cache state transition through the full cache VConnection implementation.

Recommended ATS adapter change:
- Add `cccs`, `chm`, `crra`, and `cwra` to the custom access-log format and parser, preserving raw values in per-transaction evidence.
- Correlate those fields with request ID, origin request count, phase barrier timestamps, recipient outcome, and body digest.
- Treat `cccs=1` as “retry eventually hit cache,” `chm=HIT_RWW` as “served from read-while-writer cache state,” and `crra`/`cwra` as retry counts. Do not relabel any of these as direct attachment registration.
- Run a bounded ATS RWW positive control and a partition/fallback control. Verify that instrumentation does not alter response outcomes or barrier timing materially. Keep the control exploratory unless enough independent trials support a confirmatory estimate.

## 3. Varnish Cache — 9.1.0

**Inspected source listing:** [Varnish 9.1.0 cache_hash.c source](https://fossies.org/dox/varnish-9.1.0/cache__hash_8c_source.html)

The inspected `HSH_BUSY` path:
- Inserts the request at the tail of the object-head waiting list.
- Clears the request's worker pointer while it is parked and returns `HSH_BUSY`.
- The rush path removes eligible requests from the waiting list, associates them with the object core, increments references and busy-wakeup statistics, then reschedules them.
- This is a busy-object wait-and-redispatch mechanism. It is not equivalent to Trickster PCF's progressive chunk fanout and does not itself prove the follower received a complete/correct response.

Version/provenance caveat:
- The source listing is explicitly labelled Varnish 9.1.0. The canonical upstream Git tag/commit corresponding to the tested container image has not yet been independently captured in this pass. Add the resolved image digest and source commit to the adapter provenance before describing this as an exact binary-to-source match.

## 4. NGINX cache lock — inspected source ref release-1.29.3

**Inspected source:** [ngx_http_file_cache.c at release-1.29.3](https://github.com/nginx/nginx/blob/release-1.29.3/src/http/ngx_http_file_cache.c)

Source observations:
- The lock routine checks the cache node's `updating` state and lock-age deadline under the shared-memory mutex.
- A request that cannot acquire the update lock sets `waiting`, records its wait deadline, and schedules a wait event.
- Wait callbacks are scheduled with a maximum interval of 500 ms. The wait handler rechecks whether the node is still being updated.
- When the lock timeout expires, the code logs “cache lock timeout”, clears the timeout state, and allows processing to continue rather than waiting indefinitely.
- This mechanism coordinates cache population and waiter retries. It is not evidence of progressive delivery or a native per-recipient attachment event.

Version/provenance caveat:
- The inspected source ref is release-1.29.3. This pass has not yet verified that this exact ref matches the NGINX image used in the REMNANT experiment. Do not silently equate source-ref inspection with binary provenance.

## 5. Cross-proxy evidence grading after source review

| Proxy | Strongest source-level signal inspected | What it supports | What it does not prove |
|---|---|---|---|
| Trickster Progressive 2.2.0 | PCF AddClient registration / client counter | Client entered the progressive fanout path | Complete or correct delivery |
| ATS 10.2.1 | cccs, chm, crra, cwra | Retry/cache outcome and RWW cache status | Direct follower registration or recipient authorization |
| Varnish 9.1.0 | Busy-object waiting list and rush/wakeup | Request waited on busy object and was later redispatched | Progressive stream attachment or correct recipient body |
| NGINX inspected ref | Cache-lock wait/recheck/timeout path | Request waited for cache population/update state | Progressive stream attachment or direct follower registration |

## 6. Research implication

The source review reinforces that “request coalescing” is not one uniform mechanism. PCF chunk fanout, ATS cache-read retry/RWW, Varnish busy-object redispatch, and NGINX cache-lock waiting expose different internal states. A cross-proxy comparison must not collapse these into one generic “follower attached” variable.

The narrow REMNANT question remains meaningful at the application boundary: when all recipients remain eligible under ordinary HTTP shared-cache rules, does a proxy's particular reuse path preserve per-recipient application policy and representation correctness? Existing results support a configuration-specific Varnish T1 result and a correct-divergence Trickster/ATS pilot result. They do not establish a universal product flaw or the novelty of the overall methodology.

## 7. Next actions

1. Inspect the actual adapter image references/digests and resolve exact source commits for Varnish and NGINX; resolve the Trickster 2.2.0 tag commit from the release metadata.
2. Inspect the current ATS access-log format/parser and add the four native fields if they are not already collected.
3. Execute a small ATS RWW logging positive control plus a partition/fallback control; preserve raw logs and all inconclusive outcomes.
4. If ATS fields prove useful, repeat with a predeclared larger sample. Do not claim direct attachment unless a true per-client registration event is found.
5. Continue the related-work audit separately; implementation details are not by themselves proof of novelty.

## 8. Claim boundary

This pass is a source-level implementation review, not a new experiment and not a complete formal source audit of every cache path. It does not change the Phase 7 outcome counts, does not resolve Varnish T2, does not upgrade ATS/Varnish evidence to direct attachment, and does not establish novelty.