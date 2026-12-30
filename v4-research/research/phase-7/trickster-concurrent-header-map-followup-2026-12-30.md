# Trickster shared response-header concurrency follow-up — 2026-12-30

**Scope:** pinned upstream Trickster v2.2.0, commit `7788e6dbacb461b8da009ed3d403286024c9a4cc`. This is a supplemental source/reproducer note; the historical 2026-12-16 incident record is retained unchanged.

## Current incident evidence

- REMNANT workflow run: [#52756141206](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52756141206), failed pilot job ID `163284965614`.
- Source revision: `3cc14246ec15d66185124aa908140a1bb655488a` on `research/v4-progressive-validation-audit`.
- Artifact: [#18243114196](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52756141206/artifacts/18243114196), ID `18243114196`.
- Artifact ZIP SHA-256 (from Actions artifact metadata and upload log): `b1835658597f60753ec1f7c775cf4f80050d349054a5314ca740c2d05bb1f057`.
- The artifact's Trickster Progressive container log reports `fatal error: concurrent map iteration and map write`; the stack identifies `pkg/proxy/headers.Merge`, `pkg/proxy/engines.PrepareResponseWriter`, and `pkg/proxy/engines.fetchViaObjectProxyCache`.
- In E08 repetition 2 the runner dispatched the leader but the controlled origin did not record `origin_request_received`; the origin records configuration and then abort. This is consistent with the proxy process terminating before origin arrival. The repetition is aborted and contributes zero counted recipient trial rows.
- The workflow's actual path is still `.github/workflows/v5-pilot-campaign.yml` and the artifact paths contain `v5/`. This branch has a V4/V5 path-identity inconsistency relative to the newer V4 research layout. No new V5 paths/workflows are added by this follow-up. Treat current PR branch content and the failure artifact as authoritative; do not infer that the historical run used the current V4 instrumented adapter.

## Pinned-source trace

The following exact upstream v2.2.0 facts were verified against the GitHub source at the pinned tag:

1. `progressiveCollapseForwarder.GetResp()` returns `pcf.resp` directly. The `*http.Response` and its `Header` map are shared by PCF recipients; there is no response/header clone in this accessor.
2. `newProxyRequest` creates `mapLock: &sync.Mutex{}` for each request. `proxyRequest.Clone()` also initializes a fresh mutex. These are request-local locks and do not serialize access by different collapsed recipients.
3. The PCF follower path obtains `pcf.GetResp()` and calls `PrepareResponseWriter(..., pr.upstreamResponse.Header, ...)` while holding only that request's `mapLock`.
4. `PrepareResponseWriter` calls `headers.Merge(rw.Header(), header)`; `headers.Merge` iterates the source map.
5. The ordinary non-range `proxyRequest.prepareResponse()` path mutates the same response header with `resp.Header.Del(headers.NameContentRange)`. This is a concrete candidate writer on a normal non-range leader path: the leader completes `AddClient`, then proceeds through `handleAllWrites` / `handleResponse` / `prepareResponse`, while a follower may be preparing its downstream response from the same PCF response header.
6. Other mutation sites exist (range extraction, cache/materialization metadata, response/result headers). Their existence is not evidence that they triggered this E08 repetition.

Relevant upstream files:
- [headers.Merge](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/headers/headers.go#L273-L286)
- [PrepareResponseWriter](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/httpproxy.go#L218-L239)
- [PCF response ownership and GetResp](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/progressive_collapse_forwarder.go)
- [request-local mapLock and prepareResponse](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/proxy_request.go)
- [PCF follower and leader handling](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/objectproxycache.go)

## Minimal mechanism reproducer

The companion `trickster-header-map-reproducer/header_race_test.go` models:
- a PCF accessor returning the same response pointer to two recipients;
- the follower's response preparation iterating the shared header map (the `headers.Merge` operation);
- the leader's normal non-range response preparation deleting `Content-Range` from that same map;
- separate request-local mutexes, like the pinned source.

Local test environment: Go `go1.23.2 linux/amd64`, not the upstream image's Go `1.27.2`. Results:

- Plain run repeated 5 times: 5/5 completed without a fatal runtime panic. This test does not assert that the runtime panic is deterministic; panic occurrence is scheduler-dependent.
- `go test -race -count=1 -timeout=20s`: exits non-zero as expected because the race detector reports a data race.
- Race detector read stack: `runtime.mapiterinit` in the follower's `prepareResponseWriter` iteration.
- Race detector write stack: `runtime.mapdelete_faststr` → `net/textproto.MIMEHeader.Del` → `net/http.Header.Del` → `prepareResponseNoRange`.
- This proves that the source-shaped shared-map access is racy under the forced concurrent schedule. It is a minimal mechanism reproducer, not a test running inside Trickster's actual `pkg/proxy/engines` package and not proof that this exact writer caused the historical crash.

## Disposition and next required validation

**Confirmed:** upstream v2.2.0 exposes one mutable response/header map to concurrent PCF recipients while using per-request rather than shared synchronization. The specific `Header.Del(Content-Range)` candidate races with follower header-map iteration in the standalone reproducer under Go's race detector.

**Not yet confirmed:** the exact writer goroutine responsible for workflow #52756141206. The historical stack records the iterator-side crash, not the concurrent writer. E08's failing run must not be retrospectively attributed with certainty to `Header.Del`.

No upstream or REMNANT runtime fix is applied in this follow-up. A speculative patch would be premature.

Before a fix is accepted, the remaining proof step is an instrumented build of the actual pinned Trickster `pkg/proxy/engines` package with:
- a targeted regression test at the real PCF/response-preparation call sites;
- `go test -race` over the engine test suite;
- attribution confirming the concurrent writer under the E08-equivalent request schedule.

Then the narrowest research-only fix should give each recipient a private response-header map (or otherwise use synchronization shared by all recipients for every reader and writer), preserve the existing PCF socket tests, pass the full relevant engine suite and race tests, rebuild the instrumented image, rerun the affected E08 campaign, and recheck the previously passing T1/T2 evidence. Do not relax schedule gates or count the aborted historical repetition.

## Evidence hashes

- Failed workflow artifact ZIP: `sha256:b1835658597f60753ec1f7c775cf4f80050d349054a5314ca740c2d05bb1f057`.
- The standalone test/race log are development files at this point, not GitHub Actions artifacts; their hashes are recorded in the follow-up commit details once committed.
