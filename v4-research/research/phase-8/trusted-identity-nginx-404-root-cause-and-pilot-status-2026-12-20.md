# Phase 8 — trusted identity auth-subrequest routing diagnosis and pilot status

**Recorded:** 2026-12-20  
**Scope:** Synthetic REMNANT V5 experiment only  
**Working branch:** `research/v5-phase-6-advanced-proxies`  
**Pull request:** [#18](https://github.com/trilochan-prabakar/REMNANT/pull/18)  
**Base:** `research/v5-progressive-validation-audit`

## Executive status

The original Trusted Identity Pilot Campaign failed before a protected origin request reached the Go handler. The uploaded workflow artifact confirms an Nginx `auth request unexpected status: 404` error and a client-facing HTTP 500. The origin had no authentication-decision event and no protected-request arrival event for that trial.

The root cause was the form of the Nginx `auth_request` URI. The previous directive included `?$args`. The Nginx auth-request module treats the configured argument as a subrequest URI and calls the subrequest API with a null separate-arguments parameter; it does not split the query suffix into an argument vector. The resulting subrequest did not match the exact internal `location = /_remnant_auth`, so the generic `location /` handling was selected and the Go data handler returned 404 for the unmatched path. This was a routing/configuration defect. It was not evidence of a missing Go handler, credential bypass, or a protected-origin request.

The code has been changed to use the argument-free internal URI `/_remnant_auth`. Nginx forwards the original protected request URI using a header it overwrites itself, `X-Remnant-Original-URI`; the Go identity authority parses that URI to obtain the experiment scope. The runner's configured synthetic credentials remain separate from client-claimed context. The post-fix campaign completed successfully on 2026-12-20. The trusted-identity pilot and invalid-credential warm-cache control both passed; the successful evidence and workflow provenance are recorded below.

## Failed-run provenance

| Field | Value |
|---|---|
| Workflow | REMNANT V5 Pilot Campaign |
| Run ID | `50646828703` |
| Job ID | `156279220015` |
| Job | `pilot` |
| Source commit | `7787a40e5a53b0a9b522798b5d49c4309433c2dc` |
| Event | `pull_request` |
| Artifact ID | `17374207951` |
| Artifact name | `remnant-v5-pilot-evidence` |
| Artifact bytes | 2,162,823 |
| Artifact SHA-256 | `d737823ba3cb46b85a14c452d10dc203a656431bf8bb995c27648d4febcd9117` |
| Artifact URL | https://github.com/trilochan-prabakar/REMNANT/actions/runs/50646828703/artifacts/17374207951 |

The SHA-256 above was recomputed from the downloaded ZIP and matched the digest reported by GitHub.

### Observed failure

- Origin and Nginx containers became healthy.
- The runner registered both synthetic credential mappings and created the experiment.
- The leader request received HTTP 500 from Nginx.
- Nginx error log: `auth request unexpected status: 404`.
- The Go origin log had `experiment_configured` followed by `experiment_aborted`; it had no `identity_authentication_decision` and no `origin_request_received` for the failed I03 request.
- The runner recorded an HTTP 500 response and then timed out waiting for the origin-arrival event. No rows from this attempted trial are valid experimental results.

The artifact's `provenance.json` reported source revision `8e33b0104e31e5d73ddf8420620605b3e2b288e5`, which is the checked-out source revision recorded by that runner. The workflow trigger was associated with PR commit `7787a40e5a53b0a9b522798b5d49c4309433c2dc`; these are retained as separate fields rather than conflated.

### Failed-run configuration hashes (SHA-256)

| File | SHA-256 |
|---|---|
| `v5/adapters/nginx-trusted-identity/compose.yaml` | `ff632c61d64e1db9c610dcb86115838286964cd200a963c3b6f6e1b72e13b6b0` |
| `v5/adapters/nginx-trusted-identity/nginx.conf` | `23f68ac70bd95c1708a85dac37283011ee6cd6dab3ab465e5d3f5d7e675abf61` |
| `v5/research/phase-1/examples/I03-spoofed-tenant-trusted-identity.example.yaml` | `925f06b080168bd91f3ad48d10ede75c4daa274e751075094bdcbc92a77a7e71` |

Image provenance in the same manifest:
- Nginx: requested `nginx:1.30.8-alpine`; immutable image digest `nginx@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3`.
- Go origin image ID/digest: `sha256:a6c90a63fbce1c98a3343716821812b8e0c067f499a00079aec1238c46bbf7a1`.
- Runner version `0.1.0`; runtime Python `3.12.16`; platform `Linux-7.0.0-1021-aws-x86_64-with-glibc2.43`.

## Targeted correction

1. Nginx now declares `auth_request /_remnant_auth;` with no query suffix.
2. The exact internal location proxies to `http://remnant_origin/v1/auth`.
3. The auth subrequest forwards the original protected URI in `X-Remnant-Original-URI`. That header is set by the Nginx internal location, replacing any client-provided value.
4. The Go identity authority uses `url.ParseRequestURI`, rejects malformed, absolute, host-bearing, fragment-bearing, missing-scope and unsafe-scope URIs, and obtains `experiment_id` from the parsed query.
5. The canonical principal, tenant and plan returned by the authority are the values used for the Nginx cache key and the origin context headers. The original bearer Authorization is cleared on the protected origin request.
6. Diagnostic events record authentication decision and reason without recording bearer-token values. The origin records only a boolean `authorization_forwarded` value, plus the canonical context received.

## Tests and acceptance gates added

- Go identity tests now use the gateway-supplied original-URI contract rather than query parameters on the auth handler URL.
- Invalid/missing/malformed/absolute/unsafe original-URI cases must be rejected.
- Pilot script asserts exactly 10 recipient rows and 5 followers, all rows valid, all 5 followers classified `correct_partition`, every follower claim is tenant A while authenticated tenant is tenant B, and follower body digests match their expected tenant-B body digests.
- Pilot script asserts exactly 10 authenticated-decision events, one per protected recipient row.
- Pilot script asserts that no protected origin request has Authorization forwarded.
- A separate negative control warms a cached response with a valid credential, replays the same resource with an invalid credential, then asserts HTTP 401 and no new protected-origin request.

These are acceptance conditions, not results. The pilot script must pass and the resulting artifacts must be inspected before any successful result is reported.

## Historical post-fix CI status at record creation

The latest documentation commit is `564b27b318822532294da063458d3d03d6c6d22a`. GitHub created the following pull-request workflows on that head; each was still queued at last inspection:

| Workflow | Run ID | State |
|---|---:|---|
| Pilot Campaign | `50652505391` | queued |
| Go Origin | `50652505406` | queued |
| NGINX Adapter | `50652505445` | queued |
| Python Analysis | `50652505486` | queued |
| Rust Runner | `50652505408` | queued |
| Remaining V5 validation and research workflows | `50652505402`, `50652505420`, `50652505418`, `50652505429`, `50652505563`, `50652505433`, `50652505541`, `50652505461` | queued/pending |

The origin implementation received a readability-only follow-up commit `afed2a3623a82a7db150acf811dd6837813b8158`; that commit's queued workflow runs were superseded by the latest design-status documentation commit above. Check the current PR head and the latest run attempt before making any further inference.

## Claim boundary

The experiment uses synthetic bearer credentials and an in-memory synthetic identity authority in the controlled research harness. A passing result would support only the behavior of this pinned Nginx adapter and the tested synthetic identity flow under the scenario and configuration captured by the successful run. It would not establish production authentication security, general Nginx security, or direct internal follower attachment. Runner/origin correlation remains distinct from direct proxy-internal attachment evidence.

**Superseded status:** the initial post-fix workflow was still pending when this section was written. The completed rerun and evidence are recorded below.


## Follow-up CI finding — authentication-decision count assertion

The first post-routing-fix pilot run completed the trusted-identity requests and generated 10 recipient classifications, but the campaign failed at the new diagnostic assertion. The assertion expected 30 successful authentication-decision events; the actual origin evidence contained 10.

This is consistent with the pilot's execution shape: 10 recipient rows (five leader requests and five follower requests), with one authentication subrequest per protected recipient request. There is no basis for expecting three authentication events per row. The assertion was corrected to require exactly 10 authenticated decisions, one per recipient row. This is an evidence-count correction only; no row validity, identity, body-digest, cache-partition, or invalid-credential acceptance criterion was relaxed.

- Failing post-fix workflow: [50652653633](https://github.com/trilochan-prabakar/REMNANT/actions/runs/50652653633)
- Job: `156297476750`
- Artifact: `17377387812`
- Artifact SHA-256: `bd74ecb0ddaa635574fc9998bda0fa66df8679ce4a8316631550db9b419f6c69`
- Failure message: `expected 30 successful per-recipient auth decisions, observed 10`
- Corrected assertion commit: `a18ef259054d12da63a3e1c3f57cd5c411f88ba9`

The workflow reached the trusted-identity classification step and wrote 10 recipient classifications. However, because the script stopped at the authentication-decision assertion, the invalid-credential warm-cache control was not yet reached in this run. The pilot remains unverified until a rerun passes all assertions and its evidence is inspected.


## Successful post-fix pilot — 2026-12-20

The corrected campaign completed successfully on commit `b759ffd5e3f7cfb05ab52c44ba6fbeaacbdc0481`.

| Field | Value |
|---|---|
| Workflow | REMNANT V5 Pilot Campaign |
| Run ID | `50655499870` |
| Job ID | `156306379765` |
| Job conclusion | `success` |
| Artifact ID | `17377349254` |
| Artifact name | `remnant-v5-pilot-evidence` |
| Artifact size | 7,751,902 bytes |
| Artifact SHA-256 | `ab0c87eeffe05f1fd2f3d80f16c4bbcf9643a1848bcee6265e805a89ba647f23` |
| Artifact URL | https://github.com/trilochan-prabakar/REMNANT/actions/runs/50655499870/artifacts/17377349254 |

The workflow log confirms the dedicated I03 trusted-identity pilot produced 10 valid recipient classifications; all five followers were classified `correct_partition`, had client-claimed tenant A and authenticated tenant B, and matched the expected tenant-B response-body digest. It recorded 10 successful authentication-decision events and no protected-origin request forwarded Authorization. The separate invalid-credential control passed after a valid request warmed the cache: the invalid credential received HTTP 401, the authority recorded the expected `credential_not_recognized` rejection, and no new protected-origin request was observed.

The script's success line initially still printed “30 auth decisions” despite the assertion checking 10. This was stale diagnostic text only; it did not affect the assertion or result. It has now been corrected to print 10.

The campaign is a successful bounded synthetic pilot for I03 and the invalid-credential control. It does not validate the full I01–I06 matrix, establish production authentication security, prove direct internal follower attachment, or support general claims about Nginx beyond the pinned tested configuration.
