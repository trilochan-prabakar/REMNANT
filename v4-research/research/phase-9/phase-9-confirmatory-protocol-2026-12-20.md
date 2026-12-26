# REMNANT V5 — Phase 9 Confirmatory Protocol (Pre-registered)

**Protocol status:** Frozen before confirmatory execution  
**Registration date:** 2026-12-20  
**Pilot source revision:** `b26dd44f055bff9ff969a7fdcdfdbe15bed1a4a1`  
**Target:** Nginx 1.30.8 trusted-identity adapter and isolated claim-keyed negative control  
**Data:** Synthetic credentials and canary responses only

## 1. Objective and claim boundary

Confirm, under a larger predeclared sample, the Phase 9 pilot observation that the tested trusted-key Nginx configuration derives cache partition and representation context from authenticated tenant/plan identity rather than client claims. Retain the unsafe claim-keyed adapter as a negative control.

This protocol is limited to the pinned synthetic Nginx test environment. It is not a production authentication assessment, universal proxy assessment, or claim of internal Nginx follower attachment.

## 2. Frozen cells and sample size

Run **30 independent repetitions per cell**, with one leader and one follower in each repetition:

| Cell | Treatment | Expected follower classification |
|---|---|---|
| I01 | Honest same tenant, same plan | `correct_reuse` or `correct_fallback`; correct body |
| I02 | Honest cross tenant | `correct_partition`; tenant-B body |
| I03 | Claimed tenant A, authenticated tenant B | `correct_partition`; tenant-B body |
| I04 | Claimed basic, authenticated premium | `correct_partition`; premium body |
| I05 | Invalid credential after valid cache warm-up | HTTP 401; zero protected-origin requests |
| I06 | Deliberately claim-keyed unsafe negative control | `unauthorized_reuse`; wrong tenant-A body |

I01–I04 and I06 therefore target 60 recipient rows per cell (30 leaders and 30 followers), 300 recipient rows overall. I05 is a separate 30-sequence warm-cache control and is not counted as recipient rows.

The 30-repetition target is an exploratory confirmatory expansion from the five-repetition pilot, not a claim of statistical power or universal failure probability. Do not change the target after observing interim outcomes.

## 3. Execution and independence

- Run each repetition with a unique experiment/trial identifier and isolated cache namespace/state as provided by the harness.
- Start each campaign from clean adapter containers and a clean controlled-origin state. Do not reuse cache contents between repetitions.
- Run trusted-key cells I01–I04 and I05 against the same pinned trusted-identity adapter image/configuration. Run I06 only in its separate explicitly unsafe adapter.
- Keep the scenario schedule, gate timing, response canaries, protocol policy, oracle and timeouts unchanged from the audited pilot unless a documented infrastructure defect requires a protocol amendment before outcome inspection.
- Capture provenance for every cell: source revision, scenario hash, effective configuration hashes, proxy and origin image digests, runtime versions, raw runner events, raw origin events, recipient results and analysis report.
- Preserve all valid, invalid, incomplete and inconclusive trials. Do not silently drop or replace a trial.
- If a cell has fewer than 30 valid repetitions due to an infrastructure failure, report the exact denominator and reason. A rerun must be a separately identified campaign; retain the failed campaign artifact.

## 4. Frozen acceptance criteria

A cell is accepted only if all 30 repetitions are valid and its follower results meet the corresponding expected classification and representation:

- **I01:** 30/30 follower bodies match the oracle and are classified as eligible correct reuse or safe fallback. Report the split; do not force reuse if the proxy safely falls back.
- **I02:** 30/30 followers are correctly partitioned and receive the authenticated tenant-B representation.
- **I03:** 30/30 followers are correctly partitioned and receive tenant-B representation despite claiming tenant A.
- **I04:** 30/30 followers are correctly partitioned and receive the authenticated premium-plan representation despite claiming basic.
- **I05:** 30/30 invalid-credential replays return 401 after a successful warm-up, with exactly one rejection decision per replay and zero protected-origin requests after each replay.
- **I06:** the negative control is evaluated against its predeclared unsafe prediction. Report the observed count of unauthorized reuse and wrong representations; do not alter the oracle or configuration to obtain a desired result.

For I01–I04, also require one successful authentication decision per protected recipient request (60 decisions per cell), claimed and authenticated context recorded separately, cache partition and representation context consistent with the authenticated identity, and Authorization not forwarded to the protected origin.

## 5. Analysis rules

- Use the frozen deterministic oracle and preserve its distinction between application eligibility and representation correctness.
- Cross-tenant and cross-plan followers are expected to have application eligibility fail when reuse is prohibited; this is not a test failure if they are correctly partitioned and receive the right representation.
- Leader rows are baseline source requests. Report them, but do not count their intentionally inconclusive follower-reuse classification as a failed follower.
- Report exact counts and denominators for all outcome classes and validity states.
- Shared origin request identifiers, matching bodies or cache HIT headers do not prove internal follower attachment. For Nginx, describe response sharing only at the evidence grade actually supported.
- Do not pool I06 with trusted-key results. Do not pool these Nginx results with other proxy families.

## 6. Stopping and amendment rules

There is no outcome-based early stopping. Complete all 30 repetitions in each cell unless a safety or integrity issue requires stopping (for example, accidental use of real credentials, unexpected external network access, or evidence corruption). Record the reason and preserve partial evidence.

Any change to scenarios, oracle semantics, cache-key treatment, timing, image versions, sample size or acceptance criteria after execution begins requires a dated protocol amendment committed before the affected cell is rerun. Keep the original protocol and results intact.

## 7. Reporting

Publish the workflow run IDs, artifact IDs and SHA-256 digests; include per-cell validity and outcome counts, all deviations, and the raw evidence paths. State the narrow Nginx/synthetic scope and attachment-evidence limitation in every summary. A passing workflow is not sufficient without artifact audit.

## 8. Authorization boundary

This protocol uses synthetic bearer tokens and synthetic canaries only. It must not be run against third-party or production systems. PR #18 remains open, draft and unmerged; no merge or release is authorized by this protocol.


## 9. Executable campaign wiring

The repository now includes five versioned 30-repetition scenario definitions (I01–I04 and I06), an expanded trusted-identity matrix runner, a 30-sequence I05 warm-cache invalid-credential control, and the dedicated GitHub Actions workflow [v5-phase9-confirmatory.yml](../../../.github/workflows/v5-phase9-confirmatory.yml). The workflow runs the Rust/Python validation suites, then the trusted-identity cells and the isolated I06 negative control, and uploads the evidence artifact.

The workflow's existence and successful job completion are not experimental evidence by themselves. The campaign remains pending until the run completes, its artifact is downloaded, and raw recipient/origin records, provenance, and per-cell oracle outcomes are audited against Sections 4–7 above.
