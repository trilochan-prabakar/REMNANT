# Trickster shared response-header concurrency follow-up — 2026-12-30

**Scope:** pinned upstream Trickster v2.2.0, commit `7788e6dbacb461b8da009ed3d403286024c9a4cc`. This is a supplemental source/reproducer note; the historical 2026-12-16 incident record is retained unchanged.

## Current incident evidence

- REMNANT workflow run: [#52756141206](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52756141206), failed pilot job ID `163284965614`.
- Source revision: `3cc14246ec15d66185124aa908140a1bb655488a` on `research/v4-progressive-validation-audit`.
- Artifact: [#18243114196](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52756141206/artifacts/18243114196), ID `18243114196`.
- Artifact ZIP SHA-256 (from Actions artifact metadata and upload log): `b1835658597f60753ec1f7c775cf4f80050d349054a5314ca740c2d05bb1f057`.
- The artifact's Trickster Progressive container log reports `fatal error: concurrent map iteration and map write`; the stack identifies `pkg/proxy/headers.Merge`, `pkg/proxy/engines.PrepareResponseWriter`, and `pkg/proxy/engines.fetchViaObjectProxyCache`.
- E08 repetition 1 dispatched a leader and two followers. The origin received the leader, released the headers/body gates, and completed its response; all three client requests then failed. Repetition 2 began immediately afterward. Its runner dispatched a leader but the controlled origin recorded no `origin_request_received`, only configuration followed by abort. The missing-origin event in repetition 2 is therefore downstream evidence that the proxy was already unavailable; it does not identify the repetition in which the panic originated. Repetition 2 was aborted and contributes zero counted recipient trial rows.
- The workflow's actual path is still `.github/workflows/v5-pilot-campaign.yml` and the artifact paths contain `v5/`. This branch has a V4/V5 path-identity inconsistency relative to the newer V4 research layout. No new V5 paths/workflows are added by this follow-up. Treat current PR branch content and the failure artifact as authoritative; do not infer that the historical run used the current V4 instrumented adapter.

## Pinned-source trace

The following exact upstream v2.2.0 facts were verified against the GitHub source at the pinned tag:

1. Before the research overlay, `progressiveCollapseForwarder.GetResp()` returned `pcf.resp` directly. The `*http.Response` and its `Header` map were therefore shared by PCF recipients.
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

**Confirmed:** the original v2.2.0 PCF response accessor aliases one mutable response/header map across recipients. The standalone source-shaped reproducer reports the `Header.Del(Content-Range)` candidate racing with response-header iteration under Go's race detector. The historical panic's writer goroutine remains unidentified because the fatal log only captured the iterator-side stack.

**Research-only candidate fix now staged in the instrumented overlay:** snapshot the response and header map when constructing the PCF, return a fresh response/header copy for each recipient, and move the existing ObjectProxyCache leader response-metadata mutation before PCF publication so the snapshot preserves those headers. This isolates the normal leader-side response mutation from follower map iteration. It does not modify the official Trickster image or upstream repository.

The V4 instrumented Docker build now includes an engine-package regression test that calls the pinned upstream `NewPCF`, `GetResp`, and `PrepareResponseWriter` paths while the leader's original header map is mutated. It also restores the pre-existing `TestREMNANTPCFHeadersAndChunksFlushProgressively` socket test and its response-flush overlay. The Dockerfile is configured to run both targeted tests under `go test -race -count=10`, then run the full `go test ./pkg/proxy/engines` suite, and only then build the instrumented binary.

**Not yet validated:** the upstream engine tests, race test, instrumented image build, E08 rerun, and retained T1/T2 behavior. A GitHub Actions run was triggered before the latest source-overlay corrections and must not be counted as validation. The current local runtime is Go 1.23.2 and has no Docker binary; upstream v2.2.0 requires Go 1.27.2. The next valid result must come from a new Actions run on the corrected branch head. Do not relax schedule gates or count the aborted historical repetition.

## Evidence hashes

- Failed workflow artifact ZIP: `sha256:b1835658597f60753ec1f7c775cf4f80050d349054a5314ca740c2d05bb1f057`.
- Local standalone reproducer, Go 1.23.2: `header_race_test.go` SHA-256 `167bf1ee1dbfb169a79c9ef426ef4ff087ff7967710e1e67e4bf3cf2d6e5164f`; `go.mod` SHA-256 `b40b37132832a769acdda459b3b1b43d559706d46d7721163d12843bd128901e`; race log SHA-256 `9d76a576bc760b2f169db751cd01b468320a8e85245eddd30b82eb3c3f910487`.
- Standalone plain test: `go test -count=5` passed. Race detector returned nonzero because it identified the intended concurrent map read/delete, with the read at `runtime.mapiterinit` and write through `http.Header.Del`.
- No successful instrumented-image artifact hash or post-fix E08/T1/T2 campaign evidence exists yet.


## CI correction record — 2026-12-30

- First exact-head instrumented build: [workflow run 52764241633](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52764241633), artifact ID `18247320164`, artifact ZIP SHA-256 `8e1c05a6aca861ef393277a27c19b756ee9cb57373cc8cf903b1d410f0c72ce3`.
- Runner/oracle validation and uninstrumented T2 positive control passed. Instrumented image build failed before Go compilation because `apply_instrumentation.py` contained literal backslash-t sequences inside Python triple-quoted source templates, causing a Python SyntaxError at line 49. No regression test, engine suite, instrumented runtime campaign, or post-fix T1/T2 check ran in that workflow.
- Corrected all 228 escaped-tab template sequences to literal tab characters in commit `592f89ca22065361f8e216b3fde0b23ec95255e2`. This is a build-script syntax correction only; it is not evidence that the response-map race fix works.
- Next validation must run against this corrected head. Required gates remain Python syntax/rewrite success, targeted Go race tests (10 repetitions), full `pkg/proxy/engines` suite, instrumented image build, affected E08 rerun, and T1/T2 preservation.
