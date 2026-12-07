# REMNANT V4 / PRISM-Cache — Final Closeout Decision Register

**Date:** 7 December 2026  
**Merged implementation:** `984d11081438f0b182f1047046e62b100ce60584`  
**Audit/remediation PR:** [#16](https://github.com/trilochan-prabakar/REMNANT/pull/16)  
**Decision state:** Owner-directed release closeout. Publish V4.0.0 after PR #16 and the final `main` V4 workflow pass. Independent external review and second-operator reproduction are explicitly deferred follow-up work, not represented as completed.

## Executive decision

V4's implemented scope and available experiments support the narrowed integrated-methodology contribution already stated in the research review. The public release may proceed once the audit/remediation PR passes, the corrected V4 workflow passes on the final merged `main` commit, and remaining internal findings are closed or explicitly accepted. On 7 December 2026, the project owner instructed that V4 be completed today; external scholarly/security review and independent second-operator reproduction are therefore deferred as transparent post-release follow-up, not claimed complete.

This register separates work the maintainers can complete internally from work that requires an independent person. No external review or independent second-operator reproduction is claimed complete.

## Nine-stage status

| Stage | Status | Evidence / remaining action |
|---|---|---|
| 1. Final technical audit | In progress | Findings recorded in `v4-final-technical-audit.md`. PR #16 addresses the main-branch CI trigger, SQLite path handling and dependency constraints. V4 CI passed on commit `099f850e` (run `47875174985`); the current barrier edge-case fix and final post-merge `main` workflow remain to be validated. |
| 2. Security and artifact audit | Internal review recorded; follow-up pending | `v4-final-security-artifact-audit.md` records body-free evidence controls, hash-chain limits and file-permission remediation. A dedicated temporary-file review remains outstanding. `pip-audit` passed on `constraints-v4.txt` in run `47875174985` with no known vulnerabilities reported. |
| 3. Research and novelty review | Internal review complete | `v4-final-research-review.md` supports only the narrow integrated-methodology claim. It is not an exhaustive systematic literature/patent review or independent scholarly review. |
| 4. Experimental evidence review | Internal evidence audit complete | `v4-final-evidence-audit.md` verifies 150/150 synthetic A–E records, the two-record reference dataset, and the downloaded real-proxy artifact. Five trials per proxy target remain exploratory. |
| 5. Independent reproduction package | Guide prepared; independent run pending | `v4-independent-operator-guide.md` provides setup, commands, expected outputs, provenance and discrepancy handling. A different operator must execute it. |
| 6. External reviews | Explicitly deferred post-release | No independent cybersecurity reviewer, scholarly reviewer or second operator has completed a review. These are recorded as follow-up tasks; the release will not imply they are complete. |
| 7. Real-proxy experiment decision | Decision: no V4 scope expansion | Current experiments are sufficient only for the bounded V4 exploratory proxy observations. Additional repetitions, real-proxy auth transitions, lifecycle observability and Trickster progressive streaming would materially strengthen broader claims but are deferred to V5 rather than added blindly to V4. |
| 8. Documentation and publication readiness | In progress | README, roadmap, release checklist, research review and reproduction record are corrected on PR #16; audit reports and independent-operator guide are added. Final consistency check follows CI. |
| 9. Release readiness and final approval | Conditional GO | Merge PR #16 only after all PR checks pass, then require the full V4 workflow—including the real-proxy matrix—to pass on the resulting `main` commit. Publish `v4.0.0` only after verifying the tag target and release entry. External reviews remain visibly deferred. |

## Real-proxy experiment decision

The existing five-trial matrix is acceptable for the narrowed V4 claim that REMNANT provides bounded black-box observations for selected pinned proxy releases under controlled static per-principal Authorization and private/no-store conditions.

It is **not** sufficient to claim:
- Real-proxy authentication-state transitions during an in-flight request.
- Internal follower-admission or response-streaming phase coverage.
- Trickster progressive streaming coverage.
- Generalized accuracy, universal proxy safety, or vulnerability absence.

Adding these tests to V4 now would broaden the scope and require a new experimental campaign, additional instrumentation/controls, and updated paper/evidence. They are therefore deferred to V5. V4 documentation must retain the limitations prominently.

## External review requirements

The following are genuine external dependencies:
1. An independent cybersecurity review of the source and threat model.
2. An independent research/prior-art review.
3. A second operator executing the reproduction guide and reporting exact commit, environment, outputs and checksums.

Preparing the package is not the same as completing these reviews. Their status remains **not completed / deferred**. The 7 December owner instruction authorizes the project to proceed with the B.Tech-level V4 release once internal CI and audit gates pass, while retaining these follow-ups prominently in the documentation.

## Release gate

Do not create the `v4.0.0` tag or GitHub release until:
- PR #16's required checks pass.
- PR #16 is merged.
- The updated V4 workflow passes on the exact final `main` commit, including the real-proxy job.
- The final audit report has no unresolved critical/high-severity finding.
- Remaining low/medium findings are either remediated or transparently documented and accepted.
- Independent external review and second-operator reproduction remain marked deferred, not completed.

The current state is **conditional GO** once the PR and post-merge `main` workflow gates pass.
