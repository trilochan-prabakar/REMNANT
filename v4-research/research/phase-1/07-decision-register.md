# REMNANT V4 Research — Phase 1 Decision Register

**Snapshot:** 8 December 2026.

## Frozen decisions
| ID | Decision |
|---|---|
| D01 | V4 remains frozen and unchanged. |
| D02 | Research candidate: per-recipient eligibility in HTTP request coalescing. |
| D03 | Go origin, Rust orchestrator, Python analysis. |
| D04 | The V4 research harness lives under top-level `v4-research/`. |
| D05 | YAML scenarios, JSONL events, JSON recipient results. |
| D06 | T0/T1/T2 use origin/client-observable gates, never sleeps. |
| D07 | Logical cohort membership differs from proven internal attachment. |
| D08 | Evidence grades A/B/C/U are categorical, not probabilities. |
| D09 | Five independent recipient correctness dimensions. |
| D10 | NGINX, Squid, Trickster mandatory initial integrations. |
| D11 | ATS and Varnish extended integrations. |
| D12 | Three deep integrations beat five superficial ones. |
| D13 | AI/ML allowed; oracle deterministic and auditable. |
| D14 | One proxy at a time by default on laptop. |
| D15 | V4 and root configuration remain untouched. |

## Deferred
Exact NGINX/Squid/Trickster digests (Phase 5); ATS/Varnish versions (Phase 6); Grade A instrumentation needs (per-proxy audit); exact RAM/storage/Docker cap (before large campaigns); final sample size after pilot; publication venue after results; dashboards in Phase 8; AI scenario generation in Phase 9 if valuable.

## Caveats
1. Prior-art review is substantial but not exhaustive; targeted update before submission.
2. Contribution is plausible/defensible, not absolute novelty.
3. Documented features do not prove adapter observability.
4. One origin request does not prove follower attachment.
5. T1/T2 client observation does not prove internal proxy phase.
6. no-store, private and no-cache differ.
7. Set-Cookie is not a universal HTTP caching prohibition.
8. Cache-key omission may be configuration-induced, not proxy defect.
9. Finite zero-failure campaigns cannot prove universal safety.
10. This commit is specification only; no implementation or proxy experiment is claimed.

The released V4 runtime remains preserved. The research harness is additive under `v4-research/`; root V4 Compose/package/CLI/CI files are not changed.
