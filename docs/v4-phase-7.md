# REMNANT V4 Phase 7 — Squid 7.8 Adapter and Integration

**Status:** Implemented and CI-validated on 7 December 2026.  
**Latest evidence:** [V4 CI run 47788283156](https://github.com/trilochan-prabakar/REMNANT/actions/runs/47788283156), artifact `prism-cache-v4-real-proxy-matrix` (ID `16046775575`). The exported JSON contains 140 `origin_canary_sha256` fields, zero raw `origin_canary` fields, and no `PRISM-CANARY::` marker. Earlier artifact 16044399600 is superseded for sharing because it predates export sanitization.

## Delivered

- Version-pinned `Squid78BlackBoxAdapter` using the shared HTTPX client contract.
- Loopback-only isolated integration target built from the checksum-verified Squid 7.8 source archive.
- Controlled origin with per-principal canaries, unique origin request IDs, and a bounded overlap window.
- Private/no-store cross-principal experiment with four synthetic principals.
- Per-recipient response and origin correlation evidence.
- Container/source provenance recorded in the matrix artifact.

## Executed result

Five cross-principal trials completed. Each trial observed four origin requests for four distinct principals; all four recipients received their own origin-correlated response, with no invalid recipient evidence and no cross-principal canary mismatch. The aggregate classification was SAFE for these five tested trials.

The build record confirms the Squid 7.8 source archive checksum was verified and the Squid configuration parsed successfully. The matrix artifact records the container image ID, Linux OS, and amd64 architecture.

## Interpretation boundary

The result establishes the tested response outcomes under this exact Squid 7.8 configuration and experiment. It does not prove that Squid internally admitted any particular request as a collapsed follower: the adapter exposes client-visible response completion, while origin arrivals are correlation evidence only. Five trials are exploratory, not a broad guarantee about Squid deployments or configurations.

## Completion criteria

The version-pinned adapter, isolated integration fixture, five-trial execution, evidence export, and current-head CI validation are complete. Broader phase coverage would require a supported and independently validated internal Squid lifecycle observation source.
