# REMNANT V4 Research — Post-release campaign addendum

**Date:** 30 December 2026  
**Source revision:** `d16ff326f1e4fd9dfaa9b1936635ac9b7fad2dd9`  
**Branch:** `maintenance/v4-research-identity-cleanup`  
**Purpose:** Preserve the post-release research evidence without rewriting the V4.0.0 release record or changing its original scope.

This addendum records the three completed research campaigns triggered from the maintenance branch. All four workflows on the source revision completed successfully. A green workflow means its defined validation/evidence-capture job completed; it does not convert observational timeouts into successful trials.

## Workflow and artifact index

| Campaign | Workflow | Evidence artifact | Downloaded ZIP SHA-256 |
|---|---|---|---|
| Instrumented Trickster PCF | [52703124089](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52703124089) | [18219879688](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52703124089/artifacts/18219879688) — `remnant-v4-research-trickster-pcf-instrumented` | `9af0fc0226873d0e5e2b9b830eac248b6e25f9ecdb09577b4c9a2367d45d5b05` |
| Progressive schedule validation | [52703124033](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52703124033) | [18221730575](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52703124033/artifacts/18221730575) — `remnant-v4-research-progressive-validation` | `557d6adc313547c1a0ffda471227d7dfc0a07f7f1891e90ce9bad7bbd6dbc0ba` |
| Five-adapter pilot and confirmatory tenant controls | [52703123995](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52703123995) | [18220947165](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52703123995/artifacts/18220947165) — `remnant-v4-research-pilot-evidence` | `c75568a3f2e975c78eff5a9833511d49f88c924fe0952eef1edfabca502c9074` |
| Trickster adapter smoke validation | [52703123969](https://github.com/trilochan-prabakar/REMNANT/actions/runs/52703123969) | No separate evidence artifact | — |

All four workflow runs completed with conclusion `success` on the exact source revision above.

## Instrumented Trickster progressive PCF — targeted T1/T2 result

The instrumented campaign used the upstream Trickster v2.2.0 source pin `7788e6dbacb461b8da009ed3d403286024c9a4cc` with the REMNANT research overlay. The overlay deliberately adds client-visible flush behavior for PCF response headers and each emitted body chunk. This is an intentional behavior-changing research image, not the unmodified official Trickster image.

The artifact contains:

- **T1:** 5 valid repetitions; each repetition had one leader and two followers. Both followers were registered before the held origin body gate was released.
- **T2:** 5 valid repetitions; each repetition had one leader and two followers. Both followers were registered before the later-chunk gate was released, and the first chunk was made visible while the later chunk remained withheld.
- Each phase has 15 valid recipient rows: 10 follower rows classified `correct_reuse` and five leader rows classified `inconclusive` by design. The leader is the source response, not a reuse recipient.
- Native call-site evidence records 10 PCF sessions created, 30 client registrations, 10 session-copy completions and 60 successful client chunk flushes. The 10 followers across each phase were observed registered in `ProgressiveCollapseForwarder.AddClient` before the corresponding origin gate release.

**Supported claim:** under this pinned, instrumented Trickster build and these controlled homogeneous scenarios, both T1 and T2 met the declared client-visibility and native follower-registration checks in five repetitions each.

**Limits:** registration is not by itself proof of successful stream completion; the artifact separately records complete recipient responses. The overlay changes response-flush behavior, so this result must not be attributed to stock Trickster or generalized to other proxy products. It does not establish universal cache safety.

## Five-adapter tenant-canary pilot — T0 findings

The pilot artifact contains confirmatory mixed-tenant and explicit-`Vary` controls for NGINX, Squid default, Squid StoreID, Trickster Basic and Trickster Progressive. Each report contains 300 valid recipient rows (100 repetitions × leader, same-tenant follower and cross-tenant follower).

### Omitted-`Vary` treatment

| Tested adapter configuration | Same-tenant follower | Cross-tenant follower |
|---|---|---|
| NGINX | 100/100 correct reuse | 100/100 `unauthorized_reuse` |
| Squid default | 100/100 correct reuse | 100/100 `unauthorized_reuse` |
| Squid StoreID | 100/100 correct reuse | 100/100 correct partition |
| Trickster Basic | 100/100 correct reuse | 100/100 correct partition |
| Trickster Progressive | 100/100 correct reuse | 100/100 correct partition |

The leader row is `inconclusive` by design in each report. NGINX's tested cache key and Squid's default URL-based storage key omitted the tenant dimension. The tested StoreID and Trickster configurations included tenant context in their storage/cache keys.

### Explicit-`Vary` control

All five configurations correctly partitioned the cross-tenant follower in 100/100 repetitions, with zero `unauthorized_reuse`. Same-tenant reuse was 100/100 for NGINX, Squid default and both Trickster modes. Squid StoreID recorded 92 correct reuses and eight correct fallbacks for the same-tenant follower; all 100 cross-tenant results were still correctly partitioned.

**Interpretation:** this is a reproducible, configuration-specific representation-isolation result for the exact pinned synthetic treatments. It is not a claim that NGINX or Squid are universally vulnerable. The explicit-`Vary` control and tenant-aware StoreID/cache-key controls change the observed result. Shared origin request identifiers are response-path correlation, not direct proof that a particular internal coalescing waiter attached to a flight. The confirmatory campaign is T0 and does not establish T1/T2 behavior for NGINX or Squid.

## General progressive schedule matrix — unresolved observations

The progressive-validation artifact contains **39 schedule cells**:

- 13 NGINX cells;
- 13 Trickster Basic cells;
- 13 Trickster Progressive cells.

All 39 are recorded as `observational_schedule_timeout`, with `trial_results_counted: 0`. The captured reasons are that client response headers were not observed before the T1 body-gate release, or that headers/first chunk were not observed before the T2 later-chunk release.

These are not SAFE, UNSAFE, or INCONCLUSIVE recipient classifications. They do not establish that an adapter is unsupported, and they do not establish a correctness failure. They remain unresolved schedule observations. The targeted instrumented Trickster PCF T1/T2 campaign above is a separate result and does not erase or replace these 39 matrix outcomes.

## Closeout interpretation

1. The targeted instrumented Trickster PCF T1/T2 sub-gate is satisfied for the exact build and scenarios described above.
2. The five-adapter T0 tenant-canary findings and controls are preserved with their configuration-specific claim boundaries.
3. The general progressive schedule matrix is **not complete**: all 39 cells timed out observationally and counted zero trials.
4. Phase 5 / adapter capability validation must therefore remain open; E01–E10 coverage is not declared complete.
5. No timeouts, barriers, acceptance thresholds or tests were weakened to obtain these results.
6. The original V4.0.0 release decision and its 7 December 2026 evidence audit remain historical records; this addendum is supplemental post-release research, not a retroactive change to the release claim.

At this source revision, `main` remains at `d6dee85cfa698ff7e16d4715642d97c43eff774a`. PR #17 and PR #18 remain open, draft and unmerged. Their V5-prefixed head branch names are still a separate repository-hygiene item; no branch was deleted or recreated.
