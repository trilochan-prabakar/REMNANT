# REMNANT V4 Phase 8 — Skipper Security Regression

**Status:** Upstream vulnerable/patched regression pair implemented and CI-validated on 7 December 2026. The official black-box vulnerable-release matrix remains INCONCLUSIVE and is not represented as a REMNANT reproduction.  
**Latest evidence:** [V4 CI run 47788283156](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47788283156), artifact `prism-cache-v4-real-proxy-matrix` (ID `16046775575`). The exported JSON contains 140 `origin_canary_sha256` fields, zero raw `origin_canary` fields, and no `PRISM-CANARY::` marker. Earlier artifact 16044399600 is superseded for sharing because it predates export sanitization.

## Delivered

- Pinned upstream Skipper v0.28.36 (affected candidate) and v0.28.37 (patched release).
- Dedicated CI job injects the identical upstream `TestCoalesceCrossUserConfusion` regression test into v0.28.36 and requires the expected vulnerability assertion to fail.
- Separate CI job runs the same upstream regression on v0.28.37 and requires it to pass.
- Black-box HTTPX adapter profile with client-visible response-completion observations only.
- Private/no-store cross-principal matrix, sequential completed-response reuse control, and image digest capture.
- Separate diagnostic/experimental source variants are clearly labelled as modified research builds, not official release images.

## Executed results

- **v0.28.36 upstream regression:** failed for the expected assertion that two independent upstream fetches should occur. This is the intended reproduction of the upstream-known defect.
- **v0.28.37 upstream regression:** passed.
- **Official v0.28.36 black-box matrix:** five trials, all INCONCLUSIVE. Each observed four origin requests for four principals, so no cross-principal mismatch was observed; the test did not establish the intended collapsed-follower condition. It is not evidence that the vulnerable release is safe, and it is not a successful black-box reproduction.
- **Official v0.28.37 black-box matrix:** five SAFE trials, with four principal-correlated origin requests in each trial.
- **Patched authorization/non-cacheable control:** SAFE; each recipient's response correlated to its own origin request.
- **Sequential completed-response reuse:** confirmed separately on both official versions.
- **Same-principal control:** recorded independently; it is not used to infer cross-principal safety.

## Diagnostic experiment limitations

The diagnostic build and two experimental modified builds are not official Skipper releases. The matrix artifact records failed/unfinished experiments, including a direct-backend experiment that timed out waiting for an instrumentation metric and a loopback experiment with response-collection errors. These are retained as research diagnostics and are not counted as successful official release validation.

## Interpretation boundary

The known vulnerability is established by the upstream regression test, not by a cross-principal leak observed in REMNANT's official black-box v0.28.36 run. Do not claim that the REMNANT black-box matrix reproduced the leak. The patched regression passing demonstrates the upstream fix against that exact regression, not universal safety across every Skipper route or configuration.

## Completion criteria

The pinned upstream regression pair, separate vulnerable/patched CI jobs, black-box adapter, evidence capture, and explicit inconclusive handling are complete. Further black-box reproduction would require a validated way to establish the exact request-collapse path without altering the official release behavior.
