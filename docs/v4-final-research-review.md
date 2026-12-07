# PRISM-Cache V4 — Final Prior-Art, Novelty, and Claim Verification

**Review date:** 7 December 2026  
**Repository branch:** `remnant-v4-development`  
**Reviewed implementation head:** `c948dbb6379c26f5f612659ef90ce1fa51967045` (historical source-review snapshot)
**Merged main commit:** `984d11081438f0b182f1047046e62b100ce60584`  
**Audit branch:** `v4-final-audit`
**Latest full V4 CI:** [run 47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955), all seven jobs passed
**Pull request:** [#15](https://github.com/trilochan-prabakar/REMNANT/pull/15) — merged on 7 December 2026
**Review type:** Targeted final internal review; not an independent peer review or exhaustive systematic literature review.

## Executive verdict

**Proceed with REMNANT V4 / PRISM-Cache using the narrowed integrated-methodology claim in this document.**

The review found no exact end-to-end equivalent in the academic papers, advisories, standards, tools, patents, and selected proxy source code examined. There is a plausible differentiated contribution in the combination of a controlled synthetic multi-principal in-flight coalescing harness, a credential/result-state transition at a controlled checkpoint, differential response fingerprints, pairwise identity interactions, per-recipient oracle decisions, and durable correlated evidence, paired with a separate limited black-box proxy matrix.

However, the original broader claim was too ambitious for the implemented evidence. V4 does **not** yet perform real-proxy authentication-state transitions, observe internal phases across official proxy releases, or test Trickster progressive streaming. Those capabilities must not be claimed as completed. This narrowing does not invalidate the project; it makes the contribution accurate and defensible.

## 1. What was reviewed

### Project artifacts
- `docs/v4-prior-art-register.md`
- `docs/v4-research-paper.md`
- `docs/v4-prism-cache-spec.md`
- `docs/v4-evaluation.md`
- `docs/v4-proxy-research.md`
- `docs/v4-phase-roadmap.md`
- `src/remnant/v4/core/runner.py`
- `src/remnant/v4/authentication/state.py`
- `src/remnant/v4/adapters/synthetic.py`
- `src/remnant/v4/identity/discovery.py`
- `src/remnant/v4/identity/interaction.py`
- `src/remnant/v4/scheduler/phase_scheduler.py`
- `src/remnant/v4/oracle/recipient.py`
- `src/remnant/v4/adapters/base.py`, `squid.py`, and `trickster.py`
- `scripts/v4/run_proxy_matrix.py`
- Focused tests for authentication/coalescing, runner, identity discovery, pairwise interaction, and recipient oracle.

### External standards, research, tools, advisories, and sources
- RFC 9111 and RFC 9110.
- Squid CVE-2016-10003 / SQUID-2016:10 and Squid 7.8 collapsed-forwarding source.
- Zalando Skipper GHSA-9hwf-c47m-j4pg, v0.28.36 and v0.28.37 cache-filter source, and the v0.28.37 `TestCoalesceCrossUserConfusion` regression test.
- Trickster 2.2.0 collapsed-forwarding documentation, `objectproxycache.go`, `singleflight.go`, and related tests.
- Fastly request-collapsing and streaming-miss documentation.
- OWASP Web Security Testing Guide and Web Cache Security Cheat Sheet.
- HCache, ACM CCS 2024; "Cached and Confused", USENIX Security 2020; and "Practical studies of local HTTP cache security", IEEE 2021.
- "HTTP Request Synchronization Defeats Discrepancy Attacks", arXiv:2510.09952.
- Traefik GHSA-6765-c87h-8mrf.
- Related cache/authentication patent records already in the prior-art register.

## 2. Closest prior art and overlap assessment

| Prior art | What it already establishes | Relationship to PRISM-Cache |
|---|---|---|
| Skipper GHSA-9hwf-c47m-j4pg and retained regression test | Two Authorization identities, deterministic barrier, same cold miss, private/no-store leader response, per-user response correctness | Direct overlap with the basic cross-principal cold-miss experiment. This scenario is not novel. |
| Squid CVE-2016-10003 | Private-response disclosure caused by collapsed-forwarding eligibility error | Direct historical vulnerability prior art. Not a new problem statement. |
| Trickster 2.2.0 | Basic/progressive collapsed forwarding, singleflight response sharing, Vary-based waiter suitability | The underlying coalescing and response-eligibility mechanisms are prior art. |
| Fastly request collapsing | Waiting-list model, private-response handling, response-phase joins, streaming miss and follower reprocessing | Lifecycle and private-response behavior are documented prior art. |
| RFC 9111 | Shared-cache authenticated response constraints, Vary matching, request collapsing | Normative basis, not a novel contribution. |
| OWASP WSTG / Cheat Sheet | Multi-user cache checks, request-input mutation, cache-key discovery, auth-change testing, sanitized evidence | Generic identity probing and cross-user cache testing are prior art. |
| HCache (CCS 2024) | Cache-key-aware request mutation and response-difference analysis at scale | Direct prior art for systematic cache-input discovery and differential response analysis, though not the same in-flight coalescing/auth-state harness. |
| Traefik GHSA-6765-c87h-8mrf | Cross-identity result confusion in concurrent BasicAuth verification deduplicated with singleflight | Adjacent authentication/singleflight prior art; not HTTP response-body fan-out. |
| HTTP Request Synchronization (2025) | Cross-proxy request-processing history and consistency validation across several proxy technologies | Adjacent cross-proxy methodology; not the same coalescing/auth-state testing framework. |
| Cached and Confused (USENIX 2020), IEEE local-cache study (2021) | Empirical cache-security testing and private-data exposure | Related cache-security measurement, but not direct proof of the same integrated method. |

### Source-level observations

**Skipper.** The v0.28.37 source adds a response-sharing decision: a follower reuses the leader result only when the response is storeable or the identity is already aligned through configured key headers / Vary; otherwise it fetches independently. The retained upstream regression test explicitly uses two distinct Authorization credentials and a barrier to force the cold-miss race. This is the closest direct prior art and must be acknowledged prominently.

**Trickster.** Its singleflight path deduplicates work and has a Vary-based suitability check for waiters. Its documentation already describes basic and progressive fan-out, including refusal conditions such as private/no-store, Set-Cookie, Authorization without shared-cache permission, and Vary mismatch. PRISM-Cache must not claim those mechanisms as new.

**Squid.** Collapsed forwarding and its historical private-response disclosure are longstanding prior art. The reviewed 7.8 `CollapsedForwarding.cc` is specifically shared-worker notification/synchronization code; it should not be misrepresented as the entire request-admission or response-eligibility implementation.

## 3. What the V4 implementation actually contributes

The source and tests support these implemented capabilities:

1. A controlled synthetic coalescer with resource-only and principal/resource key modes.
2. Deterministic follower admission and event journaling in the synthetic experiment.
3. Separate credential validity (valid/expired/revoked) and authentication-result (fresh/cached/delayed/failed) state.
4. A tested transition after a follower has joined and before the held leader reaches origin authorization.
5. Differential response fingerprints for selected headers and body content, plus pairwise 2x2 interaction probing.
6. Per-recipient SAFE / UNSAFE / INCONCLUSIVE decisions using expected authorization, body canaries, and principal-specific headers.
7. Body-free evidence and origin/request correlation.
8. A separate real-proxy matrix against selected pinned versions, with explicit inconclusive/invalid handling.

The implemented synthetic authentication test demonstrates a meaningful failure mode: Bob joins Alice's in-flight operation, Bob is revoked before the leader reaches origin authorization, and Bob still receives Alice's successful response. The oracle detects the foreign body canary / principal-specific header. This is a controlled synthetic finding, not a new real-proxy vulnerability discovery.

## 4. Critical implementation-to-claim gaps

### 4.1 Phase awareness is currently synthetic, not real-proxy lifecycle coverage
The adapter contract enumerates lifecycle phases, but the official Squid and Trickster adapters advertise only `RESPONSE_COMPLETE` and `response_mode="unknown"`. The matrix does not observe proxy-internal follower admission, response headers, body streaming, stale revalidation, or background refresh.

### 4.2 Real-proxy matrix does not test authentication transitions
The real-proxy runner supplies static per-principal Authorization values where enabled. It does not revoke/expire credentials or change helper-result state during an in-flight real-proxy request.

### 4.3 Uninstrumented overlap is not proof of coalescing admission
For uninstrumented targets, the runner synchronizes client starts, waits for the first origin observation, then allows a 250 ms overlap opportunity. That is not evidence that all clients joined one in-flight operation. The existing documentation correctly treats origin request counts conservatively.

### 4.4 Progressive streaming is not tested
Trickster 2.2.0 documents Progressive Collapsed Forwarding, but the current matrix's generated configuration does not enable progressive mode. Do not describe the current Trickster result as a progressive-streaming test.

### 4.5 Repetition and statistical limits
The real-proxy private/no-store matrix has five trials per target, below the documented 10-run preliminary-stability and 30-run important-finding targets. The synthetic A–E study has 30 repetitions per condition but one controlled positive-fault design in a shared execution environment. Conditions A–D redact oracle labels, so they are not accuracy comparisons. The E 30/30 result is conditional on that injected synthetic fault and is not real-proxy accuracy.

### 4.6 Identity discovery does not reveal cache-key membership
A changed response fingerprint establishes only that the tested input affected the observed response. It does not prove that a proxy uses or omits that field in its cache/coalescing key. The pairwise interaction report explicitly marks cache-key membership as not tested.

## 5. Final novelty statement to use

> PRISM-Cache is a reproducible research harness for examining principal isolation in HTTP request coalescing. It combines controlled synthetic multi-principal in-flight experiments, a credential/authentication-result state transition at a deterministic follower-admission checkpoint, differential response-identity and pairwise interaction probes, per-recipient body/header isolation oracles, and durable event/origin-correlated evidence. A separate black-box matrix provides bounded observations for selected pinned proxy releases.

Add this limitation wherever the work is described:

> Real-proxy experiments currently cover selected private/no-store cross-principal and sequential-reuse controls. They do not yet exercise real-proxy authentication-state transitions or expose internal lifecycle phases; progressive streaming has not been tested in the current matrix.

## 6. Novelty decision

- **Novel vulnerability:** No.
- **Novel singleflight/coalescing mechanism:** No.
- **Novel cache-key discovery technique:** No.
- **Novel deterministic barrier or recipient oracle in isolation:** No.
- **Exact equivalent integrated harness found in reviewed sources:** No.
- **Plausible differentiated integrated methodology/research artifact:** Yes, with the narrowed statement above.
- **Universal or legally defensible patent novelty established:** No.
- **Independent scholarly review completed:** No.

This is a positive but bounded novelty assessment. The project can proceed and be presented as an integrated research/engineering artifact. A paper must not claim that all lifecycle/authentication combinations have been evaluated across real proxies.

## 7. CI and repository state checked during review

- Implementation/source review snapshot: `c948dbb6379c26f5f612659ef90ce1fa51967045`.
- Current implementation candidate reviewed by CI: `98a217a98878eab3e009f76a55102efeb570791a`.
- [Latest V4 workflow run 47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955) on candidate head `98a217a98878eab3e009f76a55102efeb570791a`: all seven jobs passed, including clean-checkout reproduction, full V1/V2/V3/V4 regression, wheel/CLI smoke test, upstream Skipper v0.28.36/v0.28.37 regressions, cumulative A–E evaluation, and real-proxy matrix.
- The maintainer-operated WSL2 reproduction used source commit `835146a061d7e5635cdb9d289916070ce261191f`; evidence was committed at `ae9898c`. This is not independent second-operator reproduction.
- PR #15 is merged at `984d11081438f0b182f1047046e62b100ce60584`. The research conclusion remains an internal, targeted assessment; merge status does not convert it into independent scholarly review.

CI validates the implementation and the scripted experiments; it does not establish novelty.

## 8. Release/publication implication

The internal targeted prior-art and source review is complete. The project should proceed using the narrowed contribution statement. A maintainer-operated WSL2 reproduction is complete, but independent second-operator reproduction, independent external security review, and independent scholarly scrutiny remain release/publication gates. No tag, release, merge, or publication is authorized by this review.

## 9. Subsequent evidence and importer trust boundary — 7 December 2026

After the implementation/source review snapshot, the maintainer completed the documented reproduction in Ubuntu on WSL2 using Python 3.12.3 and source commit `835146a061d7e5635cdb9d289916070ce261191f`. The run produced 523 passing tests, 150 valid cumulative A–E records (30 per condition), and the two-record reference evaluation. Checksummed artifacts and environment metadata were committed at `ae9898cad20310ffd997400295ca7a5e37c981ed`. The latest branch-head CI run, [47837166955](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47837166955), passed all seven V4 jobs on `98a217a98878eab3e009f76a55102efeb570791a`.

The targeted artifact review confirms explicit allowlisting for event metadata, body-free SQLite recipient decisions, and canary hashing in proxy-matrix normalization. However, `import_proxy_matrix()` accepts a caller-supplied JSON artifact and copies a selected set of fields; it is not a universal sanitizer for arbitrary untrusted input. Treat imported matrix files as trusted controlled experiment artifacts. This limitation is documented rather than represented as a general-purpose input-sanitization guarantee.

This addendum updates evidence provenance; it does not convert the internal review into an independent audit or peer review.
