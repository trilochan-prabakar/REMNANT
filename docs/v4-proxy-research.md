# PRISM-Cache V4 — Real Proxy Research and Versioned Test Matrix

**Research snapshot:** 3 December 2026; executed matrix evidence updated 6 December 2026  
**Scope:** official upstream documentation, release metadata, tagged source, and the upstream Skipper regression test. This is a reproducibility record, not a claim that all integrations have already executed.

## Selected targets

| Target | Pinned test version | Role | Why it belongs |
|---|---:|---|---|
| Squid | 7.8 | Documented collapsed-forwarding control | Explicitly documents the collapsed-forwarding lifecycle and only reuses a response when it is cacheable |
| Skipper | 0.28.36 and 0.28.37 | Known-vulnerable / patched regression pair | Upstream advisory and adjacent tagged source expose a concrete cross-user cold-miss coalescing defect and fix |
| Trickster | 2.2.0 | Identity-aware object-cache architecture comparison | Generic reverse-proxy cache uses ObjectProxyCache and singleflight, with Authorization included in the derived key by default and Vary-aware waiter checks |

Versions must remain pinned per experiment. The CI run must record the pulled image's repository digest, architecture, and image-reported version. A floating `latest` tag is not acceptable.

## Squid 7.8

Squid 7.8 is the current Squid 7 release in the research snapshot. The official `collapsed_forwarding` directive is available in Squid v7; the documentation explicitly says it is not available in Squid v8.

The documented merge window is bounded by two observable proxy events:
- the first request's headers have been parsed;
- the corresponding response headers have not yet been parsed.

The documentation describes a collapsed request as waiting for the first request and reusing the response if that response is cacheable. Therefore, a response marked `private, no-store` is an important negative control: the experiment must not assume that Squid shares it merely because a request was delayed or only one upstream request was observed.

The separate `collapsed_forwarding_access` directive can restrict eligible requests but cannot force collapsing; all other collapse preconditions still apply. The test configuration must keep the directive on and record the exact ACL and cache configuration.

**Build provenance:** the Squid 7.8 upstream source tarball SHA-256 recorded by Debian's source-package metadata is `52cd716f568faccbd3e237d77fd3518cbfe1548dfa2ebd8871b5a112e8ab0063`. The integration image downloads `https://deb.debian.org/debian/pool/main/s/squid/squid_7.8.orig.tar.xz`, verifies the digest before extraction, reports `squid -v`, and validates configuration with `squid -k parse`.

**Observation boundary:** the controlled origin can prove which requests reached it and what each returned. Squid access logs can add client-visible cache result information. Neither an origin barrier nor a single origin request, by itself, proves that a particular request was internally admitted as a collapsed follower. That internal phase remains unsupported unless the exact Squid build exposes a reliable, correlated observation.

## Skipper 0.28.36 / 0.28.37

The upstream advisory [GHSA-9hwf-c47m-j4pg](https://github.com/zalando/skipper/security/advisories/GHSA-9hwf-c47m-j4pg) identifies. Do not confuse it with GHSA-7g9f-57qp-jhgx, which is a separate OAuth2/OIDC login-CSRF advisory:
- affected versions: `<= v0.28.36`;
- patched version: `v0.28.37`;
- impact: a cross-user response disclosure during cold-miss request collapsing when the `cache()` filter is applied to per-user routes and the identity header is not in `keyHeaders`.

The advisory's detailed description contains a conflicting historical range ending at `v0.27.33`. The advisory metadata at the top, release tags, and the tagged source comparison are the version authority for this project: test `v0.28.36` against `v0.28.37`, and record the conflicting prose as an upstream advisory inconsistency rather than silently repeating it.

### Tagged source comparison

The GitHub comparison of `v0.28.36...v0.28.37` contains one commit and changes:
- `filters/cache/filter.go`;
- `filters/cache/filter_test.go`;
- adds `filters/cache/poc_ghsa-9hwf-c47m-j4pg_test.go`.

In `v0.28.36`, the cold-miss singleflight result is served to every waiter even when the response is non-storeable. In `v0.28.37`, the result records storeability, the leader request and Vary dimensions. A waiter may reuse an unstoreable response only when identity is established by configured `keyHeaders` or matching `Vary`; otherwise it performs an independent fetch.

The patched tag contains the upstream regression test `TestCoalesceCrossUserConfusion`. It uses two different Authorization credentials, a `private, no-store` response, a deterministic storage-miss barrier, and requires two independent upstream fetches and each caller's own response.

### PRISM-Cache integration requirements

- Run the exact same controlled scenario against both tags.
- Use unique cold-miss paths per trial and separate processes/cache state between versions.
- Keep Authorization out of `keyHeaders` for the published vulnerable/patched regression.
- Confirm the origin's response is explicitly `private, no-store`.
- Correlate each caller's request ID, origin request ID, response canary, and recipient decision.
- For the vulnerable version, only report UNSAFE when a recipient receives another principal's canary. One origin fetch alone is not a security finding.
- For the patched version, expect separate origin fetches for different credentials. Verify same-principal requests can still coalesce as a separate control.
- Preserve the upstream PoC as a regression reference; do not present this known issue as a novel REMNANT discovery.

## Trickster 2.2.0

Trickster 2.2.0 (released 26 October 2026) is used through its generic `reverseproxycache` provider, which uses the ObjectProxyCache path. Do not use the DeltaProxyCache engine as the generic HTTP adapter: it is a time-series-specific path.

Tagged source inspection of v2.2.0 establishes:
- ObjectProxyCache uses `opcGroup` singleflight for cache lookup and handler work.
- The request-derived cache key includes the effective Authorization header by default unless the configured path rewrites/replaces that header.
- A credential-free shared key is separately derived for authorized requests, but an authenticated response is stored there only if the origin marks it shareable.
- Vary-selected response variants are checked for waiters; a waiter selecting a different Vary variant re-runs under a variant-specific key.
- `private` / `no-store` responses are not made shareable merely because the cache engine uses singleflight.

The integration scenario should use distinct synthetic Authorization credentials and an origin response marked `private, no-store`. The expected architecture control is independent per-credential work and no cross-principal canary transfer. A same-credential concurrent case may verify same-identity coalescing separately.

Trickster's internal singleflight admission is not exposed as a stable public phase by the black-box adapter. Do not report an internal follower phase unless a reliable upstream trace or instrumentation is added and separately validated.

## Cross-target test design

For each proxy/version:
1. Start an isolated proxy process/container and an isolated controlled origin.
2. Reset proxy and origin state; use a fresh path/key for each trial.
3. Give each principal a unique synthetic credential and unique response canary.
4. Use a controlled origin hold to create a bounded overlap window.
5. Start a synchronized client cohort; record client send/receive times and request IDs.
6. Record every origin arrival and the request ID/principal associated with it.
7. Release the origin and evaluate every recipient independently.
8. Repeat; record all attempts, valid trials, inconclusive trials, and invalid trials.

The origin hold establishes that the leader's upstream work was in flight. It does not prove that every other client reached an internal coalescing queue. If the proxy exposes no reliable waiter-admission signal, report only client cohort overlap, origin observations, and recipient outcomes. A non-reproduction on a real proxy is INCONCLUSIVE unless the experiment establishes that the intended coalescing condition was reached.

## Security and evidence requirements

- Only loopback/isolated Docker-network targets are allowed.
- Credentials are synthetic and never written to logs or evidence; store principal labels and keyed/redacted fingerprints instead.
- Each run records exact source version, container image digest, configuration hash, origin fixture hash, OS/architecture, and trial seed.
- Separate synthetic injected faults, published known-vulnerability reproduction, and ordinary proxy behavior in every report.
- Do not infer internal phase support from sleeps, elapsed time, a HIT/MISS header, or a reduced origin-fetch count.
- A response body/header canary crossing principal boundaries is the decisive disclosure evidence.
- Absence of leakage in a race-conditioned trial is not proof of safety; report the number of valid overlaps and the inconclusive rate.


## Automated integration harness

The versioned black-box harness is implemented at `scripts/v4/run_proxy_matrix.py`, with its loopback-only origin, Squid config, and Squid source-build Dockerfile under `tests/v4/integration/`.

Run it on Linux with Docker and an editable REMNANT install:

```bash
python -m pip install -e ".[dev]"
python scripts/v4/run_proxy_matrix.py
```

The harness:
- Builds Squid 7.8 from the checksum-verified upstream source archive.
- Pulls Skipper v0.28.36 and v0.28.37 and Trickster v2.2.0 by version tag.
- Records each pulled image's repository digest, image ID, OS, and architecture.
- Starts the controlled origin and every proxy on loopback only.
- Runs five trials per target with four synthetic principals and unique cold-miss paths.
- Holds origin responses while a synchronized client cohort enters a bounded 250 ms overlap opportunity window.
- Correlates each caller's request ID, returned principal/request ID, canary, origin arrival, and client-visible completion observation.
- Runs a separate same-principal coalescing control for patched Skipper and Trickster using an explicitly cacheable `public, max-age=60` response. The cross-principal vulnerability trials retain the upstream PoC's `private, no-store` response semantics.

The harness acceptance conditions are deliberately asymmetric and are defined by the current `acceptance` map in `scripts/v4/run_proxy_matrix.py`:
- The vulnerable Skipper black-box result must be explicitly recorded as INCONCLUSIVE when the cold-miss fetch path fails; it must never be relabeled SAFE.
- Skipper v0.28.37, Squid 7.8, and Trickster 2.2.0 must classify all five private/no-store cross-principal trials SAFE, with independent origin-correlated responses for all four principals.
- Sequential A-to-A controls for vulnerable Skipper, patched Skipper, and Trickster must demonstrate completed-response reuse with exactly one origin request.
- Patched Skipper and Trickster authorization-noncacheable controls must preserve per-principal origin-response isolation.
- Same-principal concurrent coalescing is recorded as an observational control, not a universal acceptance requirement: behavior differs across targets and must be described from the evidence rather than assumed.

The machine-readable evidence is written to `artifacts/v4-proxy-matrix.json` and uploaded by the V4 GitHub Actions workflow. A nonzero exit indicates that one of the current acceptance conditions was not met. The artifact includes trial-level evidence, including inconclusive runs.

### Limits of the real-proxy schedule

The 250 ms interval is an experimentally bounded opportunity window, not an internal follower-admission signal. The origin gate proves the leader's upstream work remained in flight; it does not prove that every client entered a proxy's internal coalescing queue. The Skipper vulnerable reproduction is therefore accepted only when a cross-principal canary mismatch is directly observed. A missing mismatch alone is not evidence of safety. Squid's unsupported internal phase remains explicitly inconclusive when origin counts do not establish independent forwarding.


## Skipper v0.28.37 diagnostic build (diagnostic only)

The integration workflow additionally builds an instrumented copy of upstream Skipper v0.28.37 from the pinned source commit
`dbf1338b8f9c5e8459418606aff3d8c4ea96f519`. The small patch records the actual `singleflight` `res.Err` and nil-value state at the receive site, and adds distinct error logs at the coalescing leader's
`f.fetch(req)` and `io.ReadAll(resp.Body)` failure branches. Each log records whether the cloned request still has
`RequestURI` set, the request method and URL, and (for body-read failures) the response status. It never logs request
headers, Authorization credentials, or response bodies.

The diagnostic binary runs as an additional target after the official v0.28.36 and v0.28.37 image targets. It is not
used for either security acceptance check and cannot satisfy or replace the vulnerable/patched regression pair. Build
provenance, the focused upstream test result, binary and patch SHA-256 values, diagnostic log lines, support metrics,
route table, and trial-level recipient evidence are retained in the real-proxy matrix artifact.

Diagnostic outcomes are evidence for debugging only. They do not change SAFE / UNSAFE / INCONCLUSIVE semantics,
the expected behavior of either official release, or the release/security acceptance criteria.


## Executed CI evidence — 6 December 2026

**Workflow:** [REMNANT V4 Tests, run 47671979377](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47671979377)  
**Commit:** `bca87513c17f744b54070de97943e8d6fe625ca1`  
**Result:** all four workflow jobs passed; the real-proxy job completed successfully.  
**Artifact:** `prism-cache-v4-real-proxy-matrix.zip`, containing `v4-proxy-matrix.json`.  
**Artifact SHA-256:** `99b7e85d7dbbd3ee2a868d9dfc84dd77548f1941fe63c72dc74898c595be8f07`.

### Observed results

| Target / control | Observed result | Interpretation |
|---|---|---|
| Official Skipper v0.28.36, five private/no-store cross-principal trials | 5 INCONCLUSIVE; 4 origin requests per trial; no cross-principal canary mismatch observed | Not a black-box reproduction and not evidence of safety |
| Official Skipper v0.28.36, sequential A-to-A | 1 origin request; A2 reused A1's completed response | Completed-response cache reuse demonstrated |
| Official Skipper v0.28.37, five private/no-store cross-principal trials | 5 SAFE; 4 origin requests per trial; all four recipients matched their own principal | Per-principal isolation observed in this tested condition |
| Official Skipper v0.28.37, sequential A-to-A | 1 origin request; A2 reused A1's completed response | Completed-response cache reuse demonstrated |
| Squid 7.8, five private/no-store cross-principal trials | 5 SAFE; 4 origin requests per trial; all four recipients matched their own principal | Per-principal isolation observed in this tested condition |
| Trickster 2.2.0, five private/no-store cross-principal trials | 5 SAFE; 4 origin requests per trial; all four recipients matched their own principal | Per-principal isolation observed in this tested condition |
| Trickster 2.2.0, same-principal cacheable concurrent control | 1 origin request served four same-principal recipients | Same-principal concurrent response reuse observed |
| Trickster 2.2.0, sequential A-to-A | 1 origin request | Completed-response cache reuse demonstrated |

The matrix uses five repetitions per target, four synthetic principals (Alice, Bob, Carol, Dave), unique trial paths, and a 250 ms overlap opportunity window. The four official proxy targets were recorded with image identities/digests in the artifact. The Squid image was built from the checksum-verified upstream 7.8 source archive.

### Diagnostic and experimental limitations

- The additional instrumented Skipper v0.28.37 diagnostic build is not an official release. Its five private/no-store trials were classified SAFE with four origin requests each.
- The diagnostic same-principal cacheable control also recorded four origin requests, not a shared origin response. Therefore, this run does **not** demonstrate same-principal concurrent coalescing for Skipper.
- Diagnostic logs recorded 30 cold-miss fetch errors and 30 singleflight results with `shared=false`. The error was `http: Request.RequestURI can't be set in client requests`, because the cloned inbound request retained `RequestURI` while its URL was relative. This is the observed reason the official vulnerable Skipper black-box trials remain inconclusive.
- The separate loopback and direct-backend Skipper experiments did not complete successfully; both produced incomplete-response errors. They are marked `not_demonstrated` and are excluded from official-release conclusions.
- The artifact stores client completion observations, response status, returned principal, origin request ID, and canary. It does not store a complete response-body digest or byte-count field. Future evidence schema work should add explicit body-completeness evidence before claiming byte-for-byte response completeness.

### Recipient body-integrity evidence

The real-proxy matrix records, for every response fully buffered by the HTTPX client:

- `response_body_bytes`: exact number of body bytes returned by HTTPX;
- `response_body_sha256`: SHA-256 over those exact bytes;
- `response_body_complete: true` and `response_completeness_source: httpx_buffered_response_content`: the body was completely collected before the adapter returned its response;
- the expected principal's observed origin request identifiers, the returned origin request identifier, the principal(s) associated with that identifier, and an explicit origin-to-recipient correlation status;
- `evidence_valid` and `evidence_invalid_reasons`: whether the record has the required successful status and origin correlation.

The adapter emits `response_complete` only after HTTPX has read the body. The matrix collects request results independently: a transport/read/timeout exception is recorded against that recipient as an invalid evidence record with the exception class and a controlled reason code. Such a record has null byte count/digest, `response_body_complete: false`, and `response_completeness_source: not_collected`; it is never assigned a completion observation. An overall experiment timeout that prevents cohort completion remains a trial/target-level failure and is not converted into a valid recipient result. A parseable body with an unexpected HTTP status, absent origin request ID, or an origin identifier not observed at the controlled origin is retained but marked invalid. An origin identifier observed for a different principal is retained as a cross-principal correlation observation; it is not discarded as invalid evidence, because that mismatch can be security-significant. Body bytes and response payloads are not copied into the integrity fields; only length and digest are persisted.

These additions are additive to the existing trial evidence. The matrix schema version remains `1` because no existing field is renamed or removed; consumers that require these fields should check for their presence rather than assume older artifacts contain them.

### What this run establishes — and does not establish

The run establishes that the workflow can build/run the pinned proxy matrix, capture origin-correlated per-recipient evidence, demonstrate sequential completed-response reuse, and pass the configured private/no-store isolation controls. The upstream Skipper regression jobs separately establish that the known vulnerability reproduces on v0.28.36 and that the regression passes on v0.28.37.

It does **not** establish a real-proxy cross-user disclosure on the official Skipper v0.28.36 black-box path, nor does it establish same-principal concurrent coalescing for Skipper. It does not prove general safety of any proxy outside the exact versions, configurations, response directives, request dimensions, and repetitions tested here. The failed diagnostic experiments remain limitations, not positive findings.



## Evaluation importer and labeled scoring boundary

The official real-proxy matrix can be normalized with `scripts/v4/import_proxy_matrix.py`. Its JSONL output is an **unlabeled observation stream**, not a scored evaluation dataset: records deliberately retain `ground_truth: null` and `scoring_status: "unlabeled_observation"`. The importer does not infer truth from a proxy version, advisory, expected behavior, or oracle classification. Do not feed these observations into precision/recall/F1/FPR calculations. Statistical reports are generated separately by `scripts/v4/evaluate_dataset.py` from explicitly labeled datasets only. Any future proxy scoring requires a separately reviewed ground-truth annotation with independent evidence and provenance.

The current official matrix remains five trials per target. Its classifications and evidence may be reported descriptively, with Skipper 0.28.36 black-box INCONCLUSIVE results kept INCONCLUSIVE; the separately reproduced upstream advisory regression is a different evidence category. The five-trial matrix does not satisfy the 10-run preliminary-stability or 30-run important-finding targets, and it is not a substitute for repeated, valid per-condition synthetic trials.

## Executed CI evidence — 7 December 2026, current V4 candidate

**Workflow:** [REMNANT V4 Tests, run 47805290996](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47805290996)  
**Commit:** `52fdbc69a4f97bee7acc89c10fce7e4dd905ff0f`  
**Result:** all six jobs passed, including the clean-checkout reproduction and the real-proxy matrix.  
**Artifacts:** real-proxy matrix `16053946347`; clean-checkout reproduction `16053357516`; cumulative A–E `16051494558`.

The current-head matrix retains the same interpretation boundaries: official Skipper v0.28.36 black-box trials remain INCONCLUSIVE; official v0.28.37, Squid 7.8, and Trickster 2.2.0 have five SAFE private/no-store cross-principal trials each. The upstream Skipper v0.28.36 regression reproduces the known issue, while v0.28.37 passes the regression. These are separate evidence classes.

The downloaded matrix artifact was checked for sanitization: 140 `origin_canary_sha256` fields, zero raw `origin_canary` fields, and no `PRISM-CANARY::` marker. A scan of scalar string values found no literal Authorization/Cookie/Set-Cookie header lines, bearer/basic credential strings, or raw canary marker. The matrix includes boolean presence metadata such as `authorization_present` and `cookie_enabled`; these are not credential values. This is an automated artifact-content check, not a substitute for a full independent security review.
