# Varnish T2 Client-First-Chunk Diagnostic — 2026-12-11

**Disposition:** bounded diagnostic completed; original 8 KiB T2 schedules remain intermittently invalid; root cause unresolved. Five additive T2 size-diagnostic cells produced complete five-trial reports in the final run.

## Reproduction and evidence

- Pinned proxy: Varnish 9.1.0, image digest `varnish@sha256:a1bcb3c09d4f7e8496ee42c342b8bbe8395c3631256c41e5856676a9e7f3bdff`.
- Final workflow: [Phase 7 Cross-Proxy E10 run #74](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48736433949).
- Source revision: `2d6c23d73cf091c79cb9d1b0e22d5b0f51701649`.
- Artifact: `remnant-v5-phase-7-cross-proxy-e10`, ID `16496971793`, 434,771 bytes.
- Artifact SHA-256: `07f1a4c681005509c32d438174a0baf9f1f5183a3b1b2f5a4d53212d74a26b61`.
- The artifact includes scenario snapshots, provenance manifests, recipient reports, runner/origin JSONL, raw Varnish VSL, Compose logs and image references.

## Diagnostic matrix

| T2 scenario | First origin chunk | Latest run #74 | Valid recipient rows | Notes |
|---|---:|---|---:|---|
| Original mixed E10 | ~8 KiB | Invalid; runner exit 1 | 0 | Client first-body-chunk barrier timeout; no analysis report. |
| Original all-ineligible E10 | ~8 KiB | Invalid; runner exit 1 | 0 | Same declared barrier timeout; no analysis report. |
| Mixed E10, fetch_chunksize override | ~8 KiB; Varnish fetch_chunksize=4 KiB | Invalid | 0 | Both mixed and all-ineligible 8 KiB arms still timed out; changing fetch_chunksize did not resolve the issue. |
| Mixed E10, 16 KiB | ~16 KiB | Valid, 5/5 trials | 15 | Same-tenant follower 5/5 correct_reuse; cross-tenant follower 5/5 unauthorized_reuse; leader inconclusive. An earlier independent run timed out on its first trial, demonstrating intermittency. |
| Mixed E10, 24 KiB | ~24 KiB | Valid, 5/5 trials | 15 | Same recipient outcome pattern. An earlier all-ineligible 24 KiB attempt timed out, then passed in run #74. |
| All-ineligible E10, 24 KiB | ~24 KiB | Valid, 5/5 trials | 15 | 10/10 ineligible follower rows unauthorized_reuse; five leader rows inconclusive. |
| Mixed E10, 32 KiB | ~32 KiB | Valid, 5/5 trials | 15 | Same recipient outcome pattern. |
| All-ineligible E10, 32 KiB | ~32 KiB | Valid, 5/5 trials | 15 | 10/10 ineligible follower rows unauthorized_reuse; five leader rows inconclusive. |

The five valid additive diagnostic cells comprise **25 valid independent trials and 75 valid recipient rows**. All 75 rows were classified valid by the deterministic oracle. The 25 leader rows are intentionally inconclusive and are not follower pass/fail outcomes.

A separate earlier workflow, [run #62](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48734073708), also completed the mixed 32 KiB T2 cell in 5/5 valid trials (15 valid recipient rows). This is an independent replication of the mixed 32 KiB result; it is not included in the 25-trial/75-row count for the five cells in run #74. Including that replication, the additive diagnostic evidence comprises 30 valid trials and 90 valid recipient rows.

## What the traces establish

1. In failed 8 KiB attempts, the origin event log records `origin_headers_flushed` followed almost immediately by `origin_chunk_sent`. The runner records response headers but no client-visible first body chunk before its five-second barrier expires.
2. On cleanup, the runner aborts the origin experiment. Varnish VSL then records `Fetch_Body 3 length stream`, `FetchError straight insufficient bytes`, and a backend byte count equal to the first chunk rather than the declared complete Content-Length. This VSL fetch error follows the runner timeout and origin abort; it is not evidence that the origin failed to write the first chunk.
3. Varnish VSL shows the fetch body mode as `length stream` in both successful and failed traces. The captured VSL does not expose a definitive reason why client delivery stalls in only some transactions.
4. Setting `fetch_chunksize=4k` did not eliminate the 8 KiB barrier failures.
5. The 16/24 KiB arms have passed in run #74 but have also failed in earlier independent attempts. The 24 KiB all-ineligible arm likewise failed once and passed later. Therefore the data does **not** establish a deterministic minimum first-chunk size or a size-only root cause. The 32 KiB mixed and all-ineligible arms each completed five of five trials in run #74, but five repetitions are still pilot evidence.

## Interpretation and acceptance

- The original 8 KiB T2 scenarios remain invalid/partial and must not be included in valid recipient or trial counts.
- The five additive 16/24/32 KiB diagnostic cells are valid five-repetition pilot cells and can be reported separately from the original frozen E10 scenarios.
- For the mixed cohort, the tested Varnish configuration produced 5/5 correct same-tenant reuse and 5/5 unauthorized cross-tenant reuse in each valid size cell.
- For the all-ineligible cohort, both followers were classified unauthorized_reuse in all five trials for the valid 24 and 32 KiB cells.
- These are configuration-specific recipient outcomes. Shared origin IDs and VSL request/backend links do not prove internal waiter attachment.
- Do not increase the five-second barrier timeout, relax acceptance, or call the original 8 KiB cells valid.
- Do not claim a Varnish product defect or a confirmed buffering threshold. The underlying intermittent client-delivery stall remains unresolved.

**P7.3 status:** bounded diagnosis and evidence capture complete, with root cause unresolved. The additive 16/24/32 KiB T2 pilot cells provide valid evidence for further research; the original 8 KiB T2 cells and broader confirmatory T2 matrix remain open.
