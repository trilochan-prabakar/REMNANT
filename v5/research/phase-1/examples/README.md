# Phase 1 examples

These are illustrative schema examples, not captured proxy results.

- `E10-mixed-eligibility.example.yaml`: mixed tenant/identity cohort for the central research question.
- Event and recipient-result examples will be added with the first event-protocol implementation so their fields can be generated and validated by actual component types.

No example represents an executed V5 experiment.

## Pilot cohort controls

The following are **unexecuted five-trial pilot definitions**, not results:

- `pilot-single-recipient.example.yaml`: one request, no followers; cold-miss baseline.
- `pilot-homogeneous-eligible.example.yaml`: three recipients with the same synthetic tenant and credential profile.
- `pilot-mixed-tenant.example.yaml`: one leader, one same-tenant eligible follower, and one cross-tenant follower ineligible under the declared application policy.

All three use synthetic Authorization values and `Cache-Control: public` so the HTTP shared-cache permission dimension is not confounded with the separate application-level tenant-isolation rule. The mixed scenario deliberately uses a constant body: its initial purpose is to examine response-path/origin-ID evidence and partition behavior, not to claim tenant-specific content isolation. The adapter cache-key configuration is part of the treatment and must be captured with provenance.
