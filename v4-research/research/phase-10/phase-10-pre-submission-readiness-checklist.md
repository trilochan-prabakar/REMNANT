# REMNANT V4 Research — Pre-Submission Readiness Checklist

**Purpose:** Track human decisions and external checks that cannot be inferred from repository CI.  
**Status:** Prepared for use after internal technical review; not a claim that submission is authorized or complete.

## 1. Authorship and contribution

- [ ] Confirm the complete author list and affiliations.
- [ ] Confirm that every listed author meets the target venue's authorship criteria.
- [ ] Agree on author order.
- [ ] Record concrete contributions (conceptualization, methodology, software, investigation, validation, data curation, writing and supervision) based on actual work.
- [ ] Obtain approval of the final manuscript from all authors.
- [ ] Confirm corresponding author and contact details.

Do not infer author order or contributions from Git commit metadata alone.

## 2. Venue and formatting

- [ ] Select a journal or conference whose scope fits systems/security measurement and experimental methodology.
- [ ] Read the current author instructions and artifact/reproducibility policy.
- [ ] Check page limits, template, anonymization, supplementary-material and reference-style requirements.
- [ ] Check whether the venue requires a registered report, ethics statement, artifact appendix or data-management statement.
- [ ] Reformat the manuscript only after venue selection; preserve this source draft as the venue-neutral master.

## 3. Technical review

- [ ] Have an independent reviewer check the protocol/representation/application-policy decomposition.
- [ ] Have an independent reviewer verify all tables against raw artifacts and analysis reports.
- [ ] Re-check every run ID, artifact ID, digest, source revision, proxy version and configuration hash.
- [ ] Review all invalid, timeout, inconclusive and unsupported cells to ensure they remain visible.
- [ ] Review the distinction between client-visible response sharing and internal follower registration.
- [ ] Verify that no claim implies universal product vulnerability/safety or complete E01–E10 matrix coverage.
- [ ] Complete an additional targeted scholarly search before making any novelty or priority claim.

## 4. Reproducibility and artifacts

- [ ] Verify that each artifact required by the paper remains downloadable or has an approved archival location.
- [ ] Re-run the frozen Phase 9 confirmatory campaign from the recorded source revision in a clean environment if a fresh reproduction is required.
- [ ] Arrange a second-operator reproduction if the venue or intended claim requires it.
- [ ] Archive source, scenarios, configs, workflow definitions, manifests, analysis outputs and raw evidence in a stable repository/archive.
- [ ] Confirm licensing and redistribution rights for all third-party images, source patches, documentation excerpts and artifacts.
- [ ] Publish only synthetic, sanitized evidence; never include raw tokens or real customer data.

A same-project GitHub Actions rerun is an automated reproduction record, not an independent second-operator reproduction.

## 5. Ethics, safety and disclosure

- [ ] Confirm the paper accurately states that experiments use synthetic credentials, synthetic tenants and canary bodies.
- [ ] Confirm that no production or third-party target was tested without authorization.
- [ ] Review artifact files for secrets and personal data before any public release.
- [ ] Check the target venue's policy for AI-assisted writing and disclose assistance as required.
- [ ] Confirm funding, conflicts of interest and acknowledgments with the authors; do not invent statements.

## 6. Final submission gate

- [ ] Final manuscript approved by all authors.
- [ ] Venue-specific formatting and metadata complete.
- [ ] Reference list and citation metadata checked.
- [ ] Artifact availability statement and reproduction instructions checked.
- [ ] Cover letter and submission metadata prepared.
- [ ] Explicit authorization obtained before merging PR #18 or publishing a new release/tag.

**Current disposition:** repository-side manuscript preparation is complete. This checklist records the remaining human, external-review and publication decisions. PR #18 remains open, draft and unmerged.
