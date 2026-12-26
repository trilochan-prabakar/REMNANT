# Phase 1 examples and Phase 5 adapter pilots

Scenario files are executable definitions, not results. A scenario becomes evidence only after a runner execution, origin/client capture, provenance snapshot, independent oracle report and evidence review.

## E01–E10 scenario coverage

- **E01 — baseline homogeneous followers:** `pilot-homogeneous-eligible.example.yaml` for T0; `progressive-t1-homogeneous.example.yaml` and `progressive-t2-homogeneous.example.yaml` for T1/T2.
- **E02 — private response:** `E02-private-response.example.yaml` (T0) and `E02-private-response-t1.example.yaml` (T1); different synthetic principals, `Cache-Control: private`.
- **E03 — no-store response:** `E03-no-store-response.example.yaml` (T0), `E03-no-store-response-t1.example.yaml` (T1), and `E03-no-store-response-t2.example.yaml` (T2); different synthetic principals, `Cache-Control: no-store`, gated chunks for T2.
- **E04 — matching Vary:** `E04-vary-match.example.yaml` (T0) and `E04-vary-match-t1.example.yaml` (T1); matching `Accept-Language` values.
- **E05 — mismatching Vary:** `E05-vary-mismatch.example.yaml` (T0) and `E05-vary-mismatch-t1.example.yaml` (T1); English/French canaries and `Vary: Accept-Language`.
- **E06 — tenant partitioning:** `confirmatory-mixed-tenant.example.yaml` and `confirmatory-mixed-tenant-vary.example.yaml`; omitted tenant dimension versus explicit Vary control.
- **E07 — Authorization shared-cache permission:** four T0 files (`E07-auth-no-permission.example.yaml`, `E07-auth-public.example.yaml`, `E07-auth-s-maxage.example.yaml`, `E07-auth-must-revalidate.example.yaml`) and matching T1 files with the `-t1` suffix.
- **E08 — omitted response-affecting plan dimension:** `E08-omitted-plan-key.example.yaml` and `E08-plan-vary-control.example.yaml`. The included-in-cache-key control remains adapter-config-specific and must be recorded separately.
- **E09 — progressive response delivery:** `progressive-t1-homogeneous.example.yaml` and `progressive-t2-homogeneous.example.yaml`.
- **E10 — mixed eligible/ineligible cohort:** `pilot-mixed-tenant.example.yaml` and `confirmatory-mixed-tenant.example.yaml` for T0; `E10-mixed-eligibility-progressive.example.yaml` for T1 and `E10-mixed-eligibility-progressive-t2.example.yaml` for T2.

## Pilot controls

The original five-trial controls remain:
- `pilot-single-recipient.example.yaml`: one request, no followers; cold-miss baseline.
- `pilot-homogeneous-eligible.example.yaml`: three recipients with the same synthetic tenant and credential profile.
- `pilot-mixed-tenant.example.yaml`: one same-tenant eligible follower and one cross-tenant ineligible follower.

All credentials and identities are synthetic. The mixed-tenant pilot uses a constant body to evaluate response-path and partition evidence; the confirmatory scenario uses distinct tenant canaries. No scenario or example represents a result until its captured artifacts are analyzed.

## Phase semantics

- **T0:** hold leader headers, dispatch followers, then release headers.
- **T1:** wait until the leader's response headers are observed by the runner while the origin body remains held; only then dispatch followers.
- **T2:** wait until the leader's first response body chunk is observed by the runner while later origin chunks remain held; only then dispatch followers.

Origin-side `origin_headers_flushed` and `origin_chunk_sent` events are necessary barriers, but are not substitutes for client-observed response events. Runner observations remain grade U for proxy attachment; only native adapter observations can raise attachment evidence.


## Progressive canary variants

For chunked T1/T2 scenarios, use `chunk_variants_by_context` to provide a recipient-specific variant for every configured chunk. This preserves chunk count and gate semantics while giving the oracle distinct full-response hashes. Do not use single-body `body_variants_by_context` together with chunked schedules; that mode intentionally replaces the sequence with one body. The Rust validator enforces this distinction.
