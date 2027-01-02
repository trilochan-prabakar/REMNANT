# REMNANT V4 / PRISM-Cache — Final Closeout Decision Register

**Date:** 7 December 2026  
**Merged implementation:** `984d11081438f0b182f1047046e62b100ce60584`  
**Audit/remediation PR:** [#16](https://github.com/trilochan-prabakar/REMNANT/pull/16)  
**Decision state:** GO for V4.0.0 publication. PR #16 is merged and the full post-merge `main` V4 workflow passed; the tag and GitHub release remain to be published. Independent external review and second-operator reproduction are explicitly deferred follow-up work, not represented as completed.

## Executive decision

V4's implemented scope and available experiments support the narrowed integrated-methodology contribution already stated in the research review. PR #16 merged as `c6d8e83c9290d593a379963f6560e75f550891f2`. The post-merge V4 workflow `47876712712` passed all nine jobs, including the real-proxy matrix; Nginx and Varnish workflows `47876713270` and `47876712876` also passed. On 7 December 2026, the project owner instructed that V4 be completed today; external scholarly/security review and independent second-operator reproduction are therefore deferred as transparent post-release follow-up, not claimed complete.

This register separates work the maintainers can complete internally from work that requires an independent person. No external review or independent second-operator reproduction is claimed complete.

## Nine-stage status

| Stage | Status | Evidence / remaining action |
|---|---|---|
| 1. Final technical audit | Complete (internal scope) | Findings and remediations are recorded in `v4-final-technical-audit.md`. PR #16 merged; post-merge V4 run `47876712712` passed all nine jobs on `main`. Independent external review remains deferred. |
| 2. Security and artifact audit | Targeted internal audit complete | `v4-final-security-artifact-audit.md` records body-free evidence controls, hash-chain limits, SQLite/CLI file permissions, safe YAML errors, the bounded temporary-file review, and `pip-audit` reporting no known vulnerabilities in the pinned snapshot. Not an independent penetration test or continuous monitoring. |
| 3. Research and novelty review | Internal review complete | `v4-final-research-review.md` supports only the narrow integrated-methodology claim. It is not an exhaustive systematic literature/patent review or independent scholarly review. |
| 4. Experimental evidence review | Internal evidence audit complete | `v4-final-evidence-audit.md` verifies 150/150 synthetic A–E records, the two-record reference dataset, and the downloaded real-proxy artifact. Five trials per proxy target remain exploratory. |
| 5. Independent reproduction package | Guide prepared; independent run pending | `v4-independent-operator-guide.md` provides setup, commands, expected outputs, provenance and discrepancy handling. A different operator must execute it. |
| 6. External reviews | Explicitly deferred post-release | No independent cybersecurity reviewer, scholarly reviewer or second operator has completed a review. These are recorded as follow-up tasks; the release will not imply they are complete. |
| 7. Real-proxy experiment decision | Decision: no V4 scope expansion | Current experiments are sufficient only for the bounded V4 exploratory proxy observations. Additional repetitions, real-proxy auth transitions, lifecycle observability and Trickster progressive streaming would materially strengthen broader claims but are deferred as separate future research rather than added blindly to V4. |
| 8. Documentation and publication readiness | Complete for V4.0.0 publication | README, roadmap, release checklist, research review, reproduction record, audit reports and independent-operator guide are updated. The post-merge V4, Nginx and Varnish CI runs passed. |
| 9. Release readiness and final approval | GO — publication pending | All internal audit and post-merge CI gates passed. Create `v4.0.0` on the approved `main` commit, publish the GitHub release, and verify both the tag target and release entry. External reviews remain visibly deferred. |

## Real-proxy experiment decision

The existing five-trial matrix is acceptable for the narrowed V4 claim that REMNANT provides bounded black-box observations for selected pinned proxy releases under controlled static per-principal Authorization and private/no-store conditions.

It is **not** sufficient to claim:
- Real-proxy authentication-state transitions during an in-flight request.
- Internal follower-admission or response-streaming phase coverage.
- Trickster progressive streaming coverage.
- Generalized accuracy, universal proxy safety, or vulnerability absence.

Adding these tests to V4 now would broaden the scope and require a new experimental campaign, additional instrumentation/controls, and updated paper/evidence. They therefore remain outside the frozen V4 scope and require a separately approved research effort. V4 documentation must retain the limitations prominently.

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

The current state is **GO**. Only tag and GitHub release publication remain.
