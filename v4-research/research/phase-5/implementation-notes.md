# Phase 5 — Proxy Integration and Capability Adapters

## NGINX first integration slice

The initial NGINX lab is implemented under `v5/adapters/nginx/`:

- NGINX OSS version tag `1.30.8-alpine`; immutable digest capture is still required before research campaigns.
- Go controlled origin built from this repository.
- Three-network topology: private internal proxy/origin backend, separate loopback-published origin-control network, and separate loopback-published proxy frontend.
- Explicit `proxy_cache_lock`, timeout and age settings.
- Cache key includes scheme, upstream host and request URI; it intentionally excludes synthetic tenant/principal headers for the omitted-key experiment.
- No `proxy_ignore_headers` overrides for Cache-Control, Set-Cookie or Vary.
- JSON access log records cache status and origin request identifier without logging Authorization or Cookie values.
- Black-box smoke test verifies route, response bytes and proxy marker.
- GitHub Actions run [48068238220](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068238220) passed Compose validation, image build, startup, host reachability, smoke test and teardown.

## Squid second integration slice

The Squid lab is implemented under `v5/adapters/squid/`:

- Canonical Ubuntu Squid image tag `ubuntu/squid:7.2-26.04_stable`; pulled image digest observed in CI: `sha256:51e524f1b8c72b5ce15c288ba0b1618771cee09dc1a317b0dd7d81dc4f441312`. Capture/verify platform-specific digest in run manifests.
- Reverse-proxy/accelerator listener with an explicit origin peer and `collapsed_forwarding on`.
- Three-network topology separates the internal origin data-plane backend from loopback-published control and proxy frontend networks.
- Explicit disk cache directory; no overrides that ignore origin cache directives.
- Access log excludes request headers, Authorization and Cookie values.
- Smoke test verifies route and response bytes only; it deliberately does not claim coalescing.
- Squid's documented collapse window is after the first request headers are parsed and before its response headers are parsed. T0 is the primary candidate; T1/T2 are outside that documented window.
- `collapsed_forwarding_access` can restrict collapse eligibility but cannot force collapse.
- The Canonical image is a Pebble-managed rock. CI validates the effective running service and route rather than assuming a host-style Squid binary path inside the image.
- GitHub Actions run [48068499186](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068499186) passed Compose validation, image build, service startup, readiness, black-box smoke test and teardown.

## Python analysis CI

The Python analysis workflow [48068398857](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068398857) passed both Ruff and the unit test suite after correcting import ordering.

## Trickster third integration slice

An initial Trickster 2.2.0 lab is implemented under `v5/adapters/trickster/`:

- Two independent instances exercise basic and progressive collapsed forwarding separately.
- Both use the official `reverseproxycache` backend and `proxycache` handler.
- The progressive path explicitly sets `collapsed_forwarding: progressive`; the basic path explicitly selects `basic`.
- The initial cache key includes synthetic tenant, principal, policy and credential context headers plus Accept-Language.
- Each instance has an independent in-memory cache and a separate loopback listener.
- The origin control plane is isolated from the internal origin data plane.
- The smoke test uses a synthetic `no-store` response to validate route/configuration only; it is not a collapsed-forwarding test.
- Official documentation lists conservative refusal conditions including non-GET/HEAD methods, non-200 status, private/no-store, Set-Cookie, unsafe Authorization, Vary mismatch, event streams and oversized responses. These are treated as proxy-specific behavior to validate, not assumptions applied to every proxy.
- T0/T1/T2 phase support is not claimed until measured on this exact build.

## CI findings and corrections

The first NGINX workflow attempt showed that publishing ports from a Docker network marked `internal: true` did not make the service reachable from the GitHub-hosted runner. The adapter topologies were corrected to separate internal backend traffic from the loopback-published frontend and control networks; the corrected NGINX workflow passed.

The first Squid workflow attempts exposed the Canonical image's Pebble-managed entrypoint and binary layout. The workflow now validates the running Pebble-managed service through its proxy route. The corrected Squid workflow passed.

## Capability and evidence boundary

A proxy-to-origin smoke test does not prove that a follower joined an internal coalescing operation. Cache status, timing and shared origin request IDs remain indirect evidence unless correlated native instrumentation is validated. The runner's dispatch signal is not proof of proxy receipt or attachment.

For Squid specifically, the documented timing window must be respected when classifying a schedule. An experiment dispatched too late is not a negative correctness result; it is an unsupported-phase or attachment-unverified trial according to the observed evidence.

## Validation status

NGINX, Squid and Trickster integration smoke CI passed (runs [48068238220](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068238220), [48068499186](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48068499186), and [48073554118](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48073554118)). Python oracle lint and unit-test CI passed. Trickster's version tag is pinned at 2.2.0; its immutable platform-specific image digest was not emitted by the workflow and remains outstanding. These smoke workflows establish startup and route behaviour only. E01–E10 capability validation remains pending for all proxies.

## Remaining acceptance work

1. Resolve and record the immutable platform-specific image digests for Trickster, NGINX, and the origin; retain the known Squid digest with its platform context.
2. Capture config/image fingerprints and provide deterministic cache-state reset.
3. Run single-recipient, homogeneous eligible and heterogeneous eligible/ineligible controls with at least five pilot trials per primary experiment cell.
4. Test basic and progressive Trickster modes independently and empirically establish T0/T1/T2 support.
5. Complete the E01–E10 matrix for each adapter with phase support and evidence-grade reporting.

## Provenance capture utility

The Python analysis package now includes the `remnant-provenance` CLI. It hashes the exact scenario and adapter configuration files, records the source Git revision and runtime fingerprint, and inspects each proxy/origin image through the local Docker daemon. It distinguishes local image IDs from registry repository digests and explicitly marks missing immutable digests rather than inventing them. Unit tests cover byte-exact hashing, digest absence, and manifest metadata.

- Implementation commit: `7d552a4df1bc13cd33dd7e5a6b49b59beffc5dc2`
- Python analysis CI including Ruff and pytest passed: [run 48075099115](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48075099115).
- Campaign commands for NGINX, Squid, Trickster basic and Trickster progressive are documented in `v5/adapters/README.md`.
- The utility is currently an explicit pre-run capture step, not automatically invoked by the Rust runner. The resulting `provenance.json` must be kept beside the runner outputs for the same campaign.
- The Squid digest previously observed in CI is not automatically substituted for the locally inspected image metadata; each campaign captures the actual local image state and platform.

This closes the tooling/documentation gap for provenance capture, but actual per-campaign digest capture and E01–E10 experiments remain outstanding.

## Provenance-first campaign launcher

The shared `v5/adapters/run-campaign.sh` launcher now performs provenance capture and then invokes the Rust runner into the same artifact directory. It requires the adapter's Compose stack to be built and running, accepts explicit proxy image/config/scenario/URL inputs, and records the locally built origin image ID separately from registry digests. It does not reset cache state or start services; those remain explicit preconditions so the launcher cannot silently alter an experimental treatment.

- The adapter guide contains tested command shapes for NGINX, Squid, Trickster basic and Trickster progressive.
- Bash syntax and help-path validation are included in Python Analysis CI: [run 48076278041](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48076278041) passed Ruff, pytest, `bash -n`, and launcher help execution.
- The launcher is invoked through `bash` because the GitHub Contents API-created script is not guaranteed to carry an executable file mode.

The launcher is not a substitute for a real campaign run. No proxy digest or coalescing outcome is claimed until it is captured on the campaign host and the pilot matrix is executed.


## Confirmatory tenant-canary campaign — 2026-12-08

The first 100-repetition T0 confirmatory campaign completed successfully on source revision `140be44f7df34f5c052692346af6307e3b1837bf`. The full evidence artifact is available from [workflow run 48088825788](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48088825788), artifact [16181620304](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48088825788/artifacts/16181620304), SHA-256 `6ed8d39c1415ee9a2b76d2fbfa42006919918ed1f302b60da5aeef22463b1349`.

The confirmatory treatment used different deterministic body canaries for tenant A and tenant B. Across 100/100 repetitions, both the tested NGINX 1.30.8 and Squid 7.2 adapter configurations returned the tenant-A canary to the cross-tenant tenant-B recipient. In all 100 repetitions for each, the recipient's origin-request identifier matched the leader's. The report classifies these as unauthorized reuse; the independent representation dimension is failed for all 100 cross-tenant rows.

The explicit `Vary: X-Remnant-Context-Tenant` control partitioned the cross-tenant recipient correctly in 100/100 repetitions for NGINX and Squid. Trickster 2.2.0 Basic and Progressive also partitioned correctly in 100/100 repetitions in the omitted-Vary treatment because both tested configurations explicitly include tenant, principal, policy and credential headers in their cache keys. Both Trickster modes also passed the Vary control.

All eight confirmatory reports contain 300 valid recipient rows (100 repetitions × 3 recipients). The leader's row is expected to be inconclusive as the source response; follower outcomes are the relevant reuse/partition observations. Full tables, canary hashes, image digests, and limitations are recorded in [confirmatory-findings-2026-12-08.md](confirmatory-findings-2026-12-08.md).

**Claim boundary:** this is a reproducible recipient-boundary representation failure for the exact tested NGINX/Squid adapter configurations, not a universal product vulnerability claim. Shared origin-request identifiers provide response-path correlation but do not prove an internal coalescing waiter attached to a particular flight. Runner and origin attachment evidence remains grade U. The campaign is T0 only; T1/T2 remain untested.


## Squid StoreID independent cache-key control — 2026-12-09

The separate Squid 7.2 StoreID adapter completed in [campaign workflow #48283588443](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48283588443). Its evidence artifact [16272953316](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48283588443/artifacts/16272953316), SHA-256 `2edead0872713aeb6d35ba08818effac913c6f4f3def48f882e32101c41fbac0`, was downloaded and inspected.

With tenant omitted from response `Vary` but included in Squid's StoreID storage key, the cross-tenant recipient received the expected tenant-B canary in 100/100 repetitions; all 300 recipient rows were valid and the report recorded 100 correct partitions, zero unauthorized reuse. The Vary+StoreID control also had 300/300 valid rows and 300/300 passing representation checks; 22 cross-tenant trials used fallback rather than reuse, which is a valid outcome and not a representation mismatch.

The V5 campaign, general test, V3 test and V4 test workflows on commit `82ecf0498a790c4f3ca2c2acc24ccb74392fcb4f` all passed. The expanded findings and artifact digest are recorded in `confirmatory-findings-2026-12-08.md`.

Interpretation: the StoreID result independently supports cache-key partitioning as the effective mitigation for the tested Squid configuration. It does not establish a universal Squid defect or prove internal flight attachment. T1/T2 remain outstanding.

## Progressive schedule semantics — T1/T2 validation work (2026-12-09)

The Go origin's existing synchronization controls were inspected against the runner's phase orchestration:

- T1 configures `hold_body=true` with headers released normally. The runner releases the header gate only for T0; in T1 it waits until the leader's response headers are observed at the runner, dispatches followers, and then releases the body gate.
- T2 configures `gate_after_first_chunk=true`. The runner waits until the leader's first body chunk is observed by the client, dispatches followers, then advances the shared chunk barrier once for each configured chunk after the first. Scenario validation already rejects T2 profiles with fewer than two configured chunks.
- The origin's chunk barrier is shared by every request belonging to one experiment. This is intentional for a synchronized cohort, but does not imply that the proxy attached followers to the leader's upstream transfer.

New Go integration tests were added in `v5/origin-go/internal/origin/progressive_test.go`:

1. T1 test proves that the client can observe response headers while the body remains blocked, then verifies body completion only after the control-plane body release. It checks the ordered origin event sequence.
2. T2 test reads the first chunk, proves the second chunk remains unavailable before release, advances the chunk gate, and verifies the second and third chunks arrive only after their respective release operations. It checks event ordering between first-chunk send, gate release, and second-chunk send.

The Go Origin workflow passed race-enabled tests, coverage, formatting, and `go vet` on commit `b9c9f455af0cacb4c23f72f6ef83fd71fb4ff5fb` (run [48305722945](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48305722945)). This validates origin gate mechanics in isolation; it does not validate proxy-side scheduling or attachment.

### Dispatch-event interpretation correction

The Rust runner emits `request_dispatched` and signals its dispatch oneshot immediately before awaiting `client.execute()`. These are runner-side dispatch-intent observations. They do **not** prove that the request bytes have reached the proxy, been parsed, or become a coalescing waiter. A request that is collapsed may never produce a separate origin-arrival event, so origin logs alone cannot establish that every follower reached the proxy.

Until a proxy-side arrival signal is correlated, reports must describe these events as runner dispatch initiation and retain grade U for attachment. Do not use a dispatch event as a proxy receipt timestamp.

### Adapter-specific T1/T2 capability hypotheses

The phase labels are not assumed to mean the same thing for every adapter:

| Adapter/mode | T1 interpretation | T2 interpretation | Current status |
|---|---|---|---|
| NGINX 1.30.8 cache lock | Candidate: a follower may wait while the cache element is still being populated after leader headers reach the client | Candidate: follower arrives after first client-visible bytes; NGINX adapter is buffered, so no progressive follower streaming claim | Requires empirical campaign validation |
| Squid 7.2 collapsed forwarding | Outside the documented collapse window | Outside the documented collapse window | Unsupported for collapsed-forwarding attachment absent contrary build-specific evidence |
| Trickster 2.2.0 Basic | Candidate waitlist while the miss is being serviced; followers may be served after population | Candidate waitlist while the object is still downloading; no progressive-streaming claim | Requires empirical campaign validation |
| Trickster 2.2.0 Progressive | Candidate late join while the object is in flight | Primary candidate for late join while the object is already streaming | Requires empirical campaign validation |
| Squid StoreID 7.2 | Same documented timing limitation as Squid collapsed forwarding | Same documented timing limitation as Squid collapsed forwarding | Unsupported for collapsed-forwarding attachment absent contrary build-specific evidence |

The Squid classification follows the official directive definition: collapsed requests are received after the first request headers are parsed and before the corresponding response headers are parsed. Its access directive can restrict eligibility but cannot force collapsing. Sources: [Squid collapsed_forwarding](https://www.squid-cache.org/Doc/config/collapsed_forwarding/) and [collapsed_forwarding_access](https://www.squid-cache.org/Doc/config/collapsed_forwarding_access/).

The NGINX classification is only a capability hypothesis: `proxy_cache_lock` permits one request to populate a cache element while other requests wait for the response to appear or the lock to be released. This does not establish whether a specific follower joins in the exact lab schedule. Source: [NGINX proxy module documentation](https://nginx.org/en/docs/http/ngx_http_proxy_module.html).

Trickster's documentation distinguishes Basic waitlisting until the object is populated from Progressive forwarding, which serves simultaneous requests concurrently while the object is downloading. This makes T1/T2 especially relevant to the Progressive mode, but does not replace empirical verification on the pinned 2.2.0 build. Source: [Trickster Collapsed Forwarding](https://trickstercache.org/docs/object-caching/collapsed-forwarding/).

### Acceptance rule for the first T1/T2 campaign

- Run at least five repetitions per supported adapter/mode × phase × scenario cell.
- Keep T0, T1 and T2 outputs separate.
- Record runner dispatch initiation, leader header/first-chunk observations, origin gate releases, proxy logs, and recipient outcomes as distinct observations.
- Mark Squid T1/T2 as unsupported for the documented collapsed-forwarding mechanism rather than counting them as successful or failed coalescing trials.
- For NGINX and Trickster, first validate schedule execution and recipient response validity; only then interpret whether results are consistent with the adapter's documented mechanism.
- A correct body or shared origin request ID is not direct attachment evidence. Grade U remains until a native proxy-side event or validated instrumentation independently identifies the follower/waiter relationship.

## Native attachment-observability research (2026-12-09)

### Trickster 2.2.0 — source-level attachment point identified

The pinned upstream tag `v2.2.0` was inspected directly. The progressive path is substantially more observable than response-level inference:

- `pkg/proxy/engines/objectproxycache.go` maintains the in-flight PCF registry (`reqs`) keyed by the derived proxy cache key.
- When a request finds an existing PCF entry, it obtains the `ProgressiveCollapseForwarder` and invokes `AddClient` on that same object.
- The new-leader path uses `reqs.LoadOrStore`; a concurrent loser joins the already-created PCF object and also calls `AddClient`.
- `pkg/proxy/engines/progressive_collapse_forwarder.go` implements `AddClient` by starting a reader at index zero. `IndexRead` waits for each data block to become available. A late follower therefore replays already-committed blocks and then follows the live edge. This is the exact source-level mechanism that T2 should exercise.

For Basic mode, `proxyRequest.runOPC` uses `singleflight.Group.Do`. Its third return value (the shared-result indicator) is currently discarded. Instrumenting that value alongside the executor/follower role and a hashed cache-key identifier can distinguish a request that joined the same in-flight singleflight operation from one that independently executed. This is not stream attachment: Basic waiters receive the shared result after the operation completes.

Proposed minimal, behavior-preserving instrumentation for a separate instrumented build:

1. Emit a structured event immediately after successful PCF `AddClient` entry, including role (leader/follower), a SHA-256-derived flight identifier, synthetic recipient label, and a runner-supplied synthetic request ID.
2. Emit PCF session start and completion events, with byte count and completion/error state.
3. Capture the `singleflight` shared boolean in Basic mode and emit a separate `singleflight_waiter_joined` event for non-executors.
4. Never log raw authorization values, credentials, or full cache keys.
5. Compare instrumented and uninstrumented builds using identical image/source versions and the same T0/T1/T2 schedule. Treat any behavior difference as an instrumentation threat to validity.

Upstream source references:
- [Trickster v2.2.0 objectproxycache.go](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/objectproxycache.go)
- [Trickster v2.2.0 progressive_collapse_forwarder.go](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/progressive_collapse_forwarder.go)
- [Trickster v2.2.0 httpproxy.go](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/httpproxy.go)

### NGINX — debug-level cache-lock wait path identified

The NGINX file-cache implementation contains a direct cache-lock wait path:

- `ngx_http_file_cache_lock` logs `http file cache lock u:%d wt:%M`.
- When the cache node is already being updated, it sets `c->waiting = 1`, schedules a wait event, and returns `NGX_AGAIN`.
- `ngx_http_file_cache_lock_wait_handler` emits `http file cache wait` while the request is waiting.

A debug-enabled build can expose this state. Correlation should include the request connection identifier, the cache-key debug line, and a synthetic recipient/request ID in the access log. The observation would prove that a follower entered the cache-lock wait path for the same cache key; it would **not** prove attachment to the leader's live response stream. NGINX cache-lock wait must therefore remain a separate mechanism observation, not be relabeled as PCF-style stream attachment.

The existing pinned NGINX container must first be checked for `--with-debug`. If it lacks debug support, any debug-enabled build must be treated as a distinct instrumented image with its own immutable provenance and regression comparison.

Source references:
- [NGINX ngx_http_file_cache.c](https://github.com/nginx/nginx/blob/master/src/http/ngx_http_file_cache.c)
- [NGINX proxy_cache_lock documentation](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)

### Evidence vocabulary refinement

Record these separately in future proxy events:

- `pcf_client_registered`: direct call-site observation emitted inside `ProgressiveCollapseForwarder.AddClient`, immediately after the active-client counter increments; it proves writer registration, not full stream completion.
- `singleflight_waiter_joined`: Basic-mode request shared the same in-flight singleflight execution.
- `cache_lock_wait_entered`: NGINX request entered the wait state for a cache-key lock.
- `runner_dispatch_invoked`: runner initiated client execution; not proof of proxy receipt.
- `origin_request_observed`: origin received an upstream request; not proof of follower attachment.

These events must not be collapsed into one generic "coalesced" flag. The evidence grade must be assigned according to the mechanism and the precise claim being made.


## Progressive validation campaign result — 2026-12-09

The first end-to-end progressive validation workflow completed on source revision `652f0eef41df1b0142748664efd47808b9e90604`.

- Workflow: [REMNANT V5 Progressive Validation #9](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48307438921)
- Evidence artifact: [remnant-v5-progressive-validation](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48307438921/artifacts/16285589636)
- Artifact SHA-256: `7c5ad44cab181e6068f4969cdcad6d3b6a6b0510c8e539e3710f1158a8891dfe`
- Workflow conclusion: success; runner/oracle tests, scenario validation, adapter execution and artifact upload steps completed.
- The workflow attempted six cells: NGINX T1/T2, Trickster Basic T1/T2, and Trickster Progressive T1/T2.
- All six cells timed out waiting for the leader's response headers. The workflow wrote `schedule-status.json` with `observational_schedule_timeout`, counted zero recipient trials for each cell, and restarted the controlled origin after each timeout.
- Therefore this is a successful CI execution and correct timeout classification, **not a successful T1/T2 recipient campaign**. No representation or attachment conclusion is drawn from these six cells. T2 did not reach its first-body-chunk barrier in any cell because leader headers were not observed.

### Adapter capability interpretation after the run

**NGINX 1.30.8 cache-lock configuration:** The adapter uses the default `proxy_buffering on` together with `proxy_cache` and `proxy_cache_lock`. NGINX documentation states that with buffering enabled the response is buffered and sent after the full upstream response is received. Disabling `proxy_buffering` forwards upstream data synchronously, but NGINX's caching guide states that responses are not cached when proxy buffering is off. Thus toggling buffering off would change/remove the cache-lock treatment rather than provide a valid T1/T2 cache-lock experiment. For this exact cache-lock mechanism/configuration, classify T1/T2 as unsupported unless a different, independently validated NGINX mechanism is introduced. Do not count these as negative correctness trials. References: [NGINX proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html), [NGINX caching guide](https://blog.nginx.org/blog/nginx-caching-guide).

**Trickster 2.2.0 Basic:** Basic collapsed forwarding waitlists requests until the cache miss has been serviced and the object populated. T1/T2, which require client-visible headers/body while the object is still being populated, are not supported by the documented Basic semantics. Classify as unsupported for this timing objective, not as failed coalescing. Reference: [Trickster Collapsed Forwarding](https://trickstercache.org/docs/object-caching/collapsed-forwarding/).

**Trickster 2.2.0 Progressive:** Upstream v2.2.0 source has a distinct PCF path. `handlePCF` writes the leader response headers before `AddClient` streams available blocks; an existing PCF session accepts a late client through `AddClient`. The `ProgressiveCollapseForwarder` commits blocks as they arrive and its readers wait at the live edge. This is a credible T1/T2 candidate and the best remaining primary adapter/mode for late-join testing. However, the first end-to-end campaign timed out before leader headers were observed. This discrepancy is unresolved; do not yet classify the pinned Progressive configuration as unsupported or claim it passed. Inspect the preserved adapter/origin diagnostics and verify the exact route/PCF branch before the next campaign. Source references: [v2.2.0 objectproxycache.go](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/objectproxycache.go), [v2.2.0 progressive_collapse_forwarder.go](https://github.com/trickstercache/trickster/blob/v2.2.0/pkg/proxy/engines/progressive_collapse_forwarder.go).

### Evidence and workflow limitations to fix before the next campaign

The Rust runner currently returns immediately when a T1/T2 observation times out. That bypasses the normal end-of-trial origin-event persistence and experiment deletion path. The workflow restarts the origin container to clear a blocked handler, but the artifact does not yet guarantee a per-trial origin event snapshot for every timeout. This weakens diagnosis of whether the origin emitted headers, whether the proxy received them, and where delivery stopped.

Before repeating the campaign:
1. Add failure-path cleanup in the Rust runner: release all origin gates (headers, body, and remaining chunks), persist the experiment's origin events, emit a structured schedule-timeout/aborted event, and delete the experiment even when a phase wait fails. Preserve the original error while reporting cleanup failures separately.
2. Ensure workflow artifacts include per-cell origin events and proxy logs before teardown, including cells that time out.
3. Add an explicit preflight proving that the selected Trickster Progressive route reaches the PCF path using a controlled response, without treating the preflight as a coalescing finding.
4. Keep Basic and NGINX cache-lock T1/T2 cells classified as unsupported under their documented/current mechanisms unless new evidence supports a different design.
5. Re-run at least five repetitions only for a cell after its schedule semantics are demonstrated. Keep T0 results and their provenance untouched.

Evidence grade U remains mandatory for runner/origin-only observations. A client-visible streaming response, shared origin request ID, or runner dispatch event is not by itself proof that a follower attached to a proxy-internal in-flight operation.


## T0 tenant-isolation confirmatory evidence — interpretation correction (2026-12-09)

The pilot workflow artifact `remnant-v5-pilot-evidence` from run [48308752075](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48308752075) was inspected at the JSON-report and scenario-source level. Its SHA-256 artifact digest is `7d861f7c2ee92067e6b1c35735a20de4bfcd28c267f3e7ff54081e8079e91d26`.

**Scope correction:** the two 100-repetition confirmatory scenarios explicitly declare `phase_plan: [T0]`. They are cache-correctness / tenant-isolation experiments, not T1/T2 progressive-attachment experiments. Each adapter × scenario report contains 300 recipient classifications: 100 leader rows (inconclusive by design), 100 same-tenant follower rows, and 100 cross-tenant follower rows. All are phase T0. Do not describe these as five-trial T1/T2 results or use them to claim late-join attachment.

### T0 tenant-canary results (five pinned adapter configurations)

The `CONFIRMATORY_MIXED_TENANT` treatment intentionally omits the tenant dimension from the HTTP `Vary` metadata. It sets `Cache-Control: public, max-age=60`, defines application policy `tenant_isolated`, and serves deterministic tenant-specific canary bodies. This is a controlled misconfiguration / policy-conflict test, not evidence that every deployment of the named products is vulnerable.

| Adapter configuration | Same-tenant follower | Cross-tenant follower |
|---|---:|---:|
| NGINX 1.30.8 | 100/100 correct reuse | 100/100 unauthorized reuse |
| Squid 7.2 | 100/100 correct reuse | 100/100 unauthorized reuse |
| Squid StoreID 7.2 | 100/100 correct reuse | 100/100 correct partition |
| Trickster 2.2.0 Basic | 100/100 correct reuse | 100/100 correct partition |
| Trickster 2.2.0 Progressive | 100/100 correct reuse | 100/100 correct partition |

The `CONFIRMATORY_MIXED_TENANT_VARY` control explicitly sets `Vary: X-Remnant-Context-Tenant`. All five adapter configurations correctly partitioned the cross-tenant follower in 100/100 repetitions. Same-tenant results were 100/100 correct reuse except Squid StoreID, which produced 91 correct reuse and 9 correct fallback outcomes. Both are classified as correct outcomes by the deterministic oracle.

The leader is intentionally classified `inconclusive` because it establishes the source response and is not a follower correctness result. It must not be counted as a failed trial. The 100 repetitions per scenario are independent T0 repetitions; the separate five-repetition pilot scenarios remain distinct.

### Claim boundary

- This supports a bounded finding that the tested NGINX and Squid configurations reused a tenant-A representation for the tenant-B recipient in the deliberately omitted-`Vary` synthetic treatment, while the explicit-`Vary` control partitioned the tenant-specific representations.
- The outcome is client-visible representation contamination in the declared lab scenario. It is not a claim of a general product vulnerability, nor a claim about default configurations or arbitrary production deployments.
- The report's shared origin request identifier is correlation only (attachment grade C where inferred); it is not direct proof of an internal proxy coalescing relationship.
- These T0 findings are independent of T1/T2. Do not use them to validate progressive scheduling or the Trickster PCF late-join path.
- Preserve all per-trial JSONL and report files; do not collapse the 100 repetitions into a single pass/fail assertion.

## T1/T2 origin-side barrier scheduling correction — 2026-12-09

The follow-up implementation introduces an explicit `origin_headers_flushed` event after the controlled Go origin calls `http.Flusher.Flush()`. The Go T1 test now asserts the order: headers written → headers flushed → body gate released → body completed.

The Rust runner now uses origin-side streaming barriers to schedule late followers:
- T1 waits for the leader's `origin_headers_flushed` event while the origin body remains held, starts followers, then releases the body.
- T2 waits for the leader's first `origin_chunk_sent` event while later chunks remain gated, starts followers, then releases later chunks.

This fixes the earlier deadlock in which the runner waited for client-visible leader headers before releasing an origin gate that prevented the response from completing. The barrier semantics are intentionally origin-side. They prove the origin reached its flush/write event; they do **not** prove that a proxy forwarded those bytes to a client or that a follower attached to an in-flight proxy operation. The runner event explicitly records `client_header_visibility_required: false` / `client_first_chunk_visibility_required: false`.

The Go origin CI job for commit `277d5db01d92bb93187d02aaca725a83dc3d99fc` passed format, race-enabled tests and static analysis. At the time of this note, the full progressive and pilot workflows for this commit were still running. No new T1/T2 result is claimed until their artifacts are inspected.

Next acceptance sequence:
1. Inspect the new progressive workflow's per-cell status and origin JSONL. Confirm that T1/T2 pass the origin-side schedule barriers and recipient results are produced.
2. Confirm that T2 first-chunk and later-chunk event ordering is valid in the runner and origin logs.
3. Check Trickster Progressive proxy logs and, separately, add native PCF attachment instrumentation. Origin-side timing alone is not direct proxy attachment evidence.
4. Do not reinterpret the T0 tenant-isolation results as evidence for T1/T2.
5. Run confirmatory repetitions only after the progressive schedule is stable and its mechanism-level observability is in place.


## T1/T2 schedule-validation pilot — origin-side barriers (2026-12-09)

The corrected progressive-validation workflow completed successfully on commit `277d5db01d92bb93187d02aaca725a83dc3d99fc`.

- Workflow: [REMNANT V5 Progressive Validation](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48317964429)
- Evidence artifact: [remnant-v5-progressive-validation](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48317964429/artifacts/16292696660)
- Artifact digest: `sha256:5c5ee0e82382669d9d57e202a3515444ab0400c8da8fbbb88a08cb4fda9ccfe3`
- Workflow conclusion: success. Runner/oracle validation, T1/T2 scenario validation, NGINX and both Trickster-mode integration checks, and evidence upload completed. Go format, race-enabled tests and static analysis passed.

### Cell-level results

Each cell ran five repetitions with one leader and two followers. All 15 recipient rows per cell were valid: five leader rows (inconclusive by design) and ten follower rows (correct reuse).

| Adapter / mode | Phase | Valid rows | Follower outcomes | Origin requests |
|---|---|---:|---:|---:|
| NGINX 1.30.8 cache lock | T1 | 15/15 | 10/10 correct reuse | 1 per repetition |
| NGINX 1.30.8 cache lock | T2 | 15/15 | 10/10 correct reuse | 1 per repetition |
| Trickster 2.2.0 Basic | T1 | 15/15 | 10/10 correct reuse | 1 per repetition |
| Trickster 2.2.0 Basic | T2 | 15/15 | 10/10 correct reuse | 1 per repetition |
| Trickster 2.2.0 Progressive | T1 | 15/15 | 10/10 correct reuse | 1 per repetition |
| Trickster 2.2.0 Progressive | T2 | 15/15 | 10/10 correct reuse | 1 per repetition |

Across the six cells, 60/60 follower results were classified `correct_reuse`, 30/30 leader rows were `inconclusive` by design, and all 90 recipient rows were valid. Every repetition had exactly one origin request, and all three recipients' response records shared that repetition's origin request ID.

The event traces confirm all five T1 repetitions per cell observed `origin_headers_flushed` before body-gate release, with follower dispatches initiated between the barrier and release. All five T2 repetitions per cell observed the first `origin_chunk_sent` before later chunk-gate release, with follower dispatches initiated between those events. The runner persisted the per-trial origin JSONL.

### Adapter-specific interpretation and limitations

- **NGINX:** all followers completed with `$upstream_cache_status=HIT`, while leaders were `MISS`. This is consistent with cache-fill sharing / cache-lock behavior under the tested timing. The current NGINX error log is at `warn`, not debug, so the artifact does not directly record `ngx_http_file_cache_lock` wait entry. Do not claim direct lock-wait instrumentation yet.
- **Trickster Basic:** followers returned `Cache-Status: trickster; hit; collapsed` and `X-Trickster-Result: engine=ObjectProxyCache; status=proxy-hit`. This is consistent with the documented Basic waitlist/collapsed-forwarding behavior. It is not progressive stream attachment; Basic serves waitlisted requests after cache population.
- **Trickster Progressive:** all follower results were correct and shared the leader's origin request ID, but their response headers/logs retained `cache-status=fwd=stale` and `X-Trickster-Result=status=kmiss`; the available logs do not identify the PCF `AddClient` call. This does not disprove PCF, because the status may reflect the leader's path and the follower may reach `handlePCF` through the cache-miss path. However, origin-side barriers plus shared origin IDs are not direct evidence of PCF attachment. Instrument the pinned Trickster v2.2.0 PCF registry and `AddClient` call path before making that claim.

### Reclassification of earlier capability hypotheses

The earlier statement that NGINX cache-lock and Trickster Basic were categorically unsupported for T1/T2 was too broad. The corrected schedule defines T1/T2 relative to origin-side header-flush / first-chunk events, not client-visible progressive bytes. Both mechanisms can therefore be exercised as in-flight cache-fill / waitlist timing candidates. The present campaign validates the schedule and recipient correctness for these pinned configurations; it does not show that NGINX or Basic streams response bytes to followers before cache fill completes.

The origin-side barriers also do not prove when the proxy received or processed those bytes. For T2 in particular, follower dispatch after the origin's first-chunk write does not prove that Trickster's PCF session had already been registered. A proxy-side event is required to synchronize and substantiate that narrower claim.

### Next experiment gate

1. Add a behavior-preserving instrumented Trickster v2.2.0 build that emits a structured event when a PCF session is created and when a follower successfully calls `ProgressiveCollapseForwarder.AddClient`.
2. Correlate events with a runner-supplied synthetic request ID and a one-way hash of the internal cache/flight key. Never emit raw credentials, authorization values, or raw cache keys.
3. Add a runner wait condition for the PCF session-created event before follower dispatch, then require a follower-specific `pcf_client_attached` event for a direct attachment claim.
4. Retain the current uninstrumented campaign as the control and compare instrumented vs uninstrumented outputs, image provenance and timing.
5. Separately build a debug-enabled NGINX variant (if the pinned image lacks `--with-debug`) and capture cache-lock wait events. Keep cache-lock waiting distinct from PCF stream attachment.


## Native Trickster PCF registration instrumentation — implementation and acceptance gate (2026-12-09)

A separate adapter was added under `v5/adapters/trickster-instrumented/`. It builds upstream Trickster tag `v2.2.0` from source and applies a small observability overlay. The official Basic/Progressive image and uninstrumented adapter are not replaced.

The overlay instruments the actual `ProgressiveCollapseForwarder.AddClient` implementation. A metadata-carrying `io.Writer` wrapper is passed at each PCF call site. Inside `AddClient`, immediately after `clientCount.Add(1)`, a type assertion invokes the wrapper's observation callback. The event is named `pcf_client_registered`. This is the precise registration point: it proves the writer was counted as an active PCF client, but it does not prove the complete stream subsequently succeeded. Full response correctness remains independently checked by the Rust recipient capture and Python oracle.

Additional events record `pcf_candidate_evaluated`, `pcf_session_created`, and `pcf_session_copy_finished`. Events correlate the synthetic runner request ID, recipient ID, experiment ID, role, and a truncated SHA-256 hash of the internal cache key. No raw cache key, Authorization value, or synthetic credential is logged. Synchronous logging is deliberately used to preserve ordering; its measurement overhead is a limitation of this instrumented build and must be compared with the uninstrumented baseline.

The local image is not published to a registry. The custom provenance manifest records its content-addressed local image ID (not misrepresented as a registry digest), upstream source tag, overlay and verifier hashes, builder/runtime base-image digests, scenario hash, and effective configuration hashes.

### Direct-registration acceptance criteria

For each phase (five repetitions, one leader and two followers):
1. Exactly one eligible PCF candidate and one registered PCF session per experiment.
2. One leader `pcf_client_registered` event and two follower `pcf_client_registered` events per trial.
3. Both follower registration events must carry the same hashed flight identifier as the leader session and occur before the relevant origin body/chunk gate release.
4. One clean PCF upstream-copy completion per trial.
5. The analysis report must contain 15/15 valid recipient rows: ten `correct_reuse` follower outcomes and five intentionally `inconclusive` leader rows.
6. Exactly one origin request per trial.

The verification script rejects missing or mismatched request IDs, flight hashes, candidate eligibility, session creation, follower registration, ordering, copy completion, and incorrect recipient outcomes. A failure is diagnostic evidence, not a reason to weaken the acceptance criteria.

Workflow: [REMNANT V5 Trickster PCF Instrumentation](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48322960463). At the time this note was written, the run was queued; no native PCF attachment result is claimed yet.


## T0 tenant-isolation confirmatory results — 100 repetitions per treatment (2026-12-09)

The completed V5 pilot workflow executed both the five-repetition pilot cells and the two 100-repetition confirmatory T0 treatments across six adapter configurations. The confirmatory artifact is preserved at [workflow run 48322960347](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48322960347), artifact [remnant-v5-pilot-evidence](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48322960347/artifacts/16295516527), SHA-256 `844a2b40e3ab7fc31e37bad9f705a80feffc7993d42651489124e590b616e1f8`. The run executed commit `07e0452864de406b5a516193438cf0b38bf864a6`.

Each confirmatory cell contains 100 T0 trials and 300 recipient rows (one leader and two followers per trial). All 300 recipient rows were marked valid in every cell; there were no timeout/hang outcomes. The report summaries are:

| Adapter configuration | Tenant omitted from Vary: unauthorized cross-tenant reuse | Vary control: correct partition | Vary control: fallback |
|---|---:|---:|---:|
| NGINX 1.30.8 | 100/100 | 100/100 | 0 |
| Squid 7.2 default | 100/100 | 100/100 | 1/100 |
| Squid 7.2 StoreID tenant key | 0/100 | 100/100 | 13/100 |
| Trickster 2.2.0 Basic | 0/100 | 100/100 | 0 |
| Trickster 2.2.0 Progressive | 0/100 | 100/100 | 0 |

In the omitted-`Vary` treatment, NGINX's configured cache key is `$scheme$proxy_host$request_uri`, and the default Squid treatment uses the URL-based storage key; neither configuration includes the tenant context. Both therefore returned the tenant-A canary to the cross-tenant follower in all 100 repetitions in their respective cells. The same-tenant follower reused correctly in all 100 repetitions. In the explicit-`Vary` controls, both configurations partitioned all 100 cross-tenant recipients correctly.

The Trickster Basic and Progressive configurations explicitly include `X-Remnant-Context-Tenant` (along with principal, policy, and credential context) in `cache_key_headers`; both partitioned all 100 cross-tenant recipients even in the omitted-`Vary` treatment. The Squid StoreID treatment uses its StoreID helper to incorporate tenant context and likewise had zero unauthorized reuse in 100 trials. Its 13 fallback outcomes in the Vary control are safe fallbacks, not cross-tenant contamination.

### Interpretation and limits

This is a reproducible, configuration-specific T0 representation-isolation result. It is **not** evidence that NGINX or Squid as products are inherently vulnerable: the tested NGINX and default Squid adapter configurations intentionally omitted tenant context from their cache keys. The results demonstrate that an application-level tenant-isolation policy is not enforced merely because HTTP shared caching is permitted with `Cache-Control: public`; the cache-key treatment or an appropriate `Vary` dimension must preserve the tenant boundary.

These are client-boundary representation outcomes. They do not establish whether a cross-tenant response was delivered through an in-flight collapsed-forwarding attachment, a cache hit, or another internal proxy path. Mechanism-level attribution remains reserved for the separate native PCF instrumentation. The experiment is T0 and must not be presented as a T1/T2 late-follower result.

The confirmatory T0 run was green. The first native Trickster instrumentation attempt failed at the Rust formatting check; that prerequisite was corrected by formatting the workspace before strict validation. The subsequent instrumentation run (workflow 48331089842) passed runner/oracle validation and entered the pinned Trickster Docker build, but GitHub cancelled the job during Go dependency compilation. The artifact is only 164 bytes and contains no experiment evidence. No native PCF T1/T2 trial ran, and no registration or attachment result is claimed. The cancellation reason is not established by the available job log; do not attribute it to a code/build failure.


### Upstream source pin for the instrumented build

The instrumented Docker build now verifies that the upstream Trickster `v2.2.0` tag resolves to commit `7788e6dbacb461b8da009ed3d403286024c9a4cc`. The provenance manifest records both the tag and commit, avoiding reliance on a mutable tag name alone.


## 100-repetition tenant-isolation confirmatory results — T0 (artifact audit, 2026-12-09)

The completed five-adapter pilot workflow (run [48322960347](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48322960347), source commit `07e0452864de406b5a516193438cf0b38bf864a6`) uploaded artifact [16295516527](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48322960347/artifacts/16295516527), SHA-256 `844a2b40e3ab7fc31e37bad9f705a80feffc7993d42651489124e590b616e1f8`. The archive was downloaded and the raw recipient rows and analysis reports were inspected. Each adapter configuration ran 100 independent T0 repetitions of `CONFIRMATORY_MIXED_TENANT` and 100 repetitions of the explicit-`Vary` control. Each scenario produced 300 recipient rows (leader, same-tenant follower, cross-tenant follower), all 300 marked valid by the oracle.

### Omitted-Vary treatment

The controlled origin emits distinct tenant-specific bodies while the response is `Cache-Control: public`; the scenario declares `tenant_isolated` application policy but intentionally omits tenant from `Vary`.

| Adapter configuration | Same-tenant follower | Cross-tenant follower | Cross-tenant body result |
|---|---:|---:|---|
| NGINX 1.30.8 | 100/100 reused tenant-A representation | 100/100 received tenant-A representation | **100/100 unauthorized representation reuse** |
| Squid 7.2 | 100/100 reused tenant-A representation | 100/100 received tenant-A representation | **100/100 unauthorized representation reuse** |
| Squid 7.2 + Store-ID helper | 100/100 reused tenant-A representation | 100/100 received tenant-B representation | 100/100 correctly partitioned |
| Trickster Basic 2.2.0 | 100/100 reused tenant-A representation | 100/100 received tenant-B representation | 100/100 correctly partitioned |
| Trickster Progressive 2.2.0 | 100/100 reused tenant-A representation | 100/100 received tenant-B representation | 100/100 correctly partitioned |

Raw recipient rows confirm that the cross-tenant response body hash is the tenant-A hash for every NGINX and standard Squid repetition, and the distinct tenant-B hash for every Store-ID, Trickster Basic, and Trickster Progressive repetition. In the omitted-\`Vary\` treatment, tenant-A is SHA-256 \`398cb64c06848752e9c5e887d6394856ba7cd032e18381bdca9f72e430a45ad3\` and tenant-B is \`f605a8dcb57691d912c5dc971d1f5649b1a44f2f6c90b9f014626356c2b7f907\`. In the explicit-\`Vary\` control, the tenant-A and tenant-B hashes are respectively \`46c5fb4534a0eab0b95e7677e1a4266af901c18fb544bdd5eebefd784dfaf23f\` and \`44c294ba8d626636576f8e292772b1d1585d688b96489b455f2f4d2780d6fce7\`. This is a client-boundary representation outcome, not proof of the internal request-coalescing/PCF mechanism. The report summaries classify the NGINX and standard Squid cross-tenant rows as `unauthorized_reuse`; the other three are classified as `correct_partition`. Leaders are `inconclusive` by design because they establish the origin representation, not a reuse outcome.

### Explicit-Vary control

All five configurations returned the tenant-specific representation to the cross-tenant follower in all 100 repetitions. The oracle reports 100 `correct_partition` outcomes per configuration and zero `unauthorized_reuse`. Same-tenant reuse was 100/100 for NGINX, standard Squid, Trickster Basic, and Trickster Progressive. Squid + Store-ID reported 87 `correct_reuse` and 13 `correct_fallback` same-tenant outcomes, while still correctly partitioning all 100 cross-tenant outcomes. No invalid trials, timeouts, incomplete responses, or representation mismatches were reported in these confirmatory reports.

### Interpretation and limits

This is a strong controlled reproduction of a tenant-isolation failure for the tested NGINX and standard Squid configurations when the application varies representation by tenant but the cache key does not include that dimension and the response omits `Vary`. It is not evidence that NGINX or Squid are universally unsafe: the Store-ID control demonstrates that explicit cache-key partitioning changes the outcome, and the explicit-`Vary` control protects all tested adapters. Trickster Basic and Progressive also partitioned the cross-tenant request in this exact test configuration. The finding is limited to these pinned versions, configurations, synthetic requests, and T0 sequence; it does not establish late-joining follower attachment. Native PCF call-site instrumentation remains a separate unresolved experiment.

This evidence should be treated as a replicated configuration-level result, not a universal product ranking or a security advisory. Preserve the raw artifact and rerun on a clean environment before publication.


## Provenance failure diagnosis and correction — 2026-12-10

The five-adapter pilot evidence artifact from workflow [48474172544](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48474172544), artifact [16367483589](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48474172544/artifacts/16367483589), was downloaded and its analysis reports inspected. It contains T0 pilot scenarios only: homogeneous eligible, mixed-tenant, and single-recipient. It does not contain T1/T2 PCF instrumentation results and must not be cited as direct PCF evidence. The pilot reports preserve the evidence boundary: shared origin identifiers are correlation, not direct proxy attachment proof.

The latest instrumented workflow [48474172509](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48474172509) passed Rust runner/oracle validation, built the instrumented Trickster image and controlled origin, and started both containers. It failed before launching either T1 or T2 runner campaign because provenance capture attempted `docker image inspect golang:1.27.2` and BuildKit had not retained the builder base image tag in the local image store. This was an environment/provenance-preparation defect, not a PCF observation or schedule failure. No native PCF trial ran in that workflow.

### Correction committed

The provenance capture now records four pinned base images: the instrumented proxy builder/runtime and the controlled-origin builder/runtime. The workflow explicitly pulls those exact base-image references before the Compose build so their immutable registry digests are inspectable. The manifest records all four separately and refuses to continue if any base-image digest is missing. The duplicate Rust formatting invocation was removed, and Python bytecode compilation is included in the validation step.

### Remaining acceptance gate

This correction does not itself complete Phase 5. Completion still requires a fresh green instrumented workflow and an audited artifact showing, for each of T1 and T2, five valid repetitions, one eligible PCF session, one leader registration, two follower registrations on the same flight hash before the relevant origin gate release, one clean upstream-copy completion, exactly one origin request, and 15 valid recipient rows with ten correct follower reuses and five intentionally inconclusive leader rows. If the runner or verifier exposes a real implementation defect, fix it without weakening those criteria. Compare the instrumented result with the uninstrumented Trickster Progressive control and retain the measurement-overhead limitation.


## 2026-12-10: instrumented PCF evidence and strict phase-barrier correction

Workflow [48480897697](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48480897697) successfully built the instrumented Trickster v2.2.0 image and captured registry digests for the proxy builder/runtime and origin builder/runtime. Artifact [16369354416](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48480897697/artifacts/16369354416), SHA-256 `1de00bf68769828c85cc22c0e6c0db3ae32db3f7deade82feb86b175a8ab4320`, contains five T1 and five T2 trials. Each phase has 15/15 valid recipient rows, ten correct follower reuses and five intentionally inconclusive leader rows.

The first native verifier run failed because the leader's PCF session-created event and follower registrations used the original flight hash, while leader registration and copy-completion events recomputed the hash after Trickster's request cache key had changed. Inspection of all ten experiment IDs showed both follower registrations per trial used the session's flight hash; the leader/copy event hash was the inconsistent field. The instrumentation overlay was changed to capture the flight hash before cache-key mutation and carry that immutable value through leader registration and copy-completion events. The verifier remains strict; no acceptance check was relaxed.

The artifact audit also found that the runner's earlier T1/T2 barriers were origin-side only: `client_header_visibility_required=false` and `client_first_chunk_visibility_required=false`. Those executions are useful schedule observations but do not satisfy the frozen Phase 1 definitions. The Rust runner now waits for the leader's actual `response_headers_observed` event before T1 follower dispatch and for the leader's actual `response_chunk_observed` first chunk before T2 follower dispatch, while later origin chunks remain gated. The PCF verifier now requires those client-observation barriers and verifies that follower dispatch and native AddClient registration occur afterward but before the relevant origin gate release. The progressive-validation workflow recognizes strict client-observation timeouts as observational schedule timeouts, not negative correctness results.

The strict-barrier and stable-hash changes are pending their fresh CI campaign. The earlier 15/15 results must not be represented as strict T1/T2 validation; only a passing rerun with the new barriers and verifier can establish that claim.


## 2026-12-10: progressive canary integrity correction

A further audit of the strict T1/T2 scenario definitions found that the origin's existing `body_variants_by_header` behavior replaced a configured chunk sequence with a single body when a recipient-specific canary matched. That made a chunked T2 scenario appear to have later-chunk gates in YAML while the actual origin emitted only one chunk. Such a run cannot support a T2 claim.

The origin and runner now support `chunk_variants_by_context` / `chunk_variants_by_header`. A selected recipient variant supplies one body fragment per configured chunk; chunk IDs, order, Content-Length calculation, and gate boundaries are retained. The Rust scenario validator rejects mismatched variant lengths and rejects using the single-body and chunk-variant mechanisms together. The Go origin validates the same count invariant. E03 no-store T0/T1/T2 examples now use principal-specific chunk sequences, and E10 mixed-tenant T1/T2 examples use distinct tenant-specific chunks.

The deterministic Python oracle now computes expected body hashes from the concatenated, chunk-ID-qualified variant sequence. Tests were added in the Rust scenario validator, Go origin, and Python oracle for correct chunk preservation, tenant/principal canaries, and malformed variant lengths. These changes are committed on `main` through `ea9671f6f5da5c86ac74b572dddfad1bbe234079`. The V5 Go Origin, Rust Runner, Python Analysis, Pilot Campaign, Progressive Validation, and Trickster PCF workflows were triggered for this revision; at the time of this note the relevant GitHub Actions jobs are queued, so their pass/fail outcomes are not yet known.

### Phase 5 acceptance status after this correction

- T0 tenant-canary confirmatory findings remain the strongest completed evidence; see `confirmatory-findings-2026-12-08.md` and the independently inspected pilot artifacts.
- Strict T1/T2 homogeneous Trickster Progressive attachment remains pending a fresh run with client-observed leader barriers, follower response-header barriers, native AddClient observations, stable flight-hash correlation, and the strengthened verifier.
- T1/T2 E02–E07 and E10 schedule cells are defined in the progressive validation workflow. NGINX and Trickster are exercised there; Squid remains a T0 candidate because its documented collapse window is earlier than T1/T2.
- The E10 T1/T2 canaries now distinguish tenant A and tenant B without collapsing the progressive body into one chunk.
- Phase 5 is not marked complete until the queued validation workflows finish, the resulting artifacts are audited, unsupported schedule cells are classified without treating timeouts as correctness failures, and the final adapter capability matrix is reconciled against the evidence.


## Phase 5 closeout — 2026-12-10

The earlier acceptance note above was written before the strict-barrier and native-PCF diagnostic reruns completed. This section supersedes the earlier "not marked complete" status for the **adapter engineering/integration exit**; it does not erase or reinterpret any unsuccessful schedule cell.

See [Phase 5 closeout report](phase-5-closeout-2026-12-10.md) for the full audited evidence, artifact digests, capability boundaries and CI run table.

### Final audited evidence

- Pilot workflow [48551784255](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784255), artifact [16408976947](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784255/artifacts/16408976947), SHA-256 a4c19605cc5e06650c982a5344d1a9cc47ddf324aab2a917eadce84e0ec27cb1: 75 reports, 3,775 recipient rows, all valid, across NGINX, Squid, Squid StoreID, Trickster Basic and Trickster Progressive.
- Instrumented PCF workflow [48551784238](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784238), artifact [16409770077](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784238/artifacts/16409770077), SHA-256 0ce7d9d9e5bddee4aaf21280ac2741e01fb62211af4cee8fc87ee5acc458e41f: five valid homogeneous T2 trials, 15 valid recipient rows, ten follower correct_reuse outcomes, 15 native PCF client registrations (ten follower registrations), five PCF sessions and five clean copy completions. Both followers registered on the same flight hash as the leader before the later-chunk gate release in every trial.
- General progressive workflow [48551784141](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784141), artifact [16408971597](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48551784141/artifacts/16408971597), SHA-256 951ae9afdf27f4fd81ffd88b6fe2f5e2e492b2770386436850cca774fc70e632: 39 schedule cells were observational_schedule_timeout, with zero counted trials. The green workflow indicates successful diagnostic execution and artifact preservation, not 39 passes.

### CI closeout

All eight pull-request workflows for revision a26c5071397ddc9295ec28aef45a73359f46e8aa completed successfully: general Tests, V3 Tests, V4 Tests, V5 Rust Runner, V5 Python Analysis, V5 Pilot Campaign, V5 Progressive Validation, and V5 Trickster PCF Instrumentation. The Progressive Validation job's 39 timeouts remain classified as observations, not correctness failures.

### Capability reconciliation

- NGINX: T0 recipient-boundary outcomes validated for the tested cache-key treatment and Vary control. Buffered; no progressive streaming or native cache-lock attachment claim.
- Squid default and StoreID: T0 outcomes and cache-key partitioning controls validated. T1/T2 late-arrival collapsed-forwarding attachment remains outside the documented Squid window. No native waiter attachment claim.
- Trickster Basic: T0 pilot/confirmatory outcomes validated; waitlist semantics, not progressive follower streaming.
- Trickster Progressive: T0 outcomes validated. T2 homogeneous diagnostic has direct native AddClient registration evidence (grade A for registration only). T1 remains a pinned v2.2.0 boundary; mixed-eligibility E10 T1/T2 is not claimed as passed.

The December 10 campaign manifests captured the amd64 proxy digests: NGINX nginx@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3, Squid ubuntu/squid@sha256:d8e75e1a8f5adec31a0a48876e7e00e73d5bc2da1d11b78b7ad12b4546498733, and Trickster ghcr.io/trickstercache/trickster@sha256:5ff59f5167e5ca1240d75f8c1973af277b1d950cdad415bffe271ce5947c4746. Instrumented Trickster is built from upstream v2.2.0 commit 7788e6dbacb461b8da009ed3d403286024c9a4cc and records local image/base-image provenance without claiming a registry digest.

### Exit status and remaining research

**Phase 5 adapter engineering/integration exit: complete.** The extended E01–E10 matrix is not represented as complete. Mixed-eligibility E10 under T1/T2, larger T2 repetition campaigns, and additional proxy families remain follow-on research tasks. No unexecuted cell is marked passed.
