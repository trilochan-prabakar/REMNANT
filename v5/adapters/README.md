# REMNANT V5 Proxy Adapters

Adapters are version- and configuration-specific. A directory is not considered research-validated merely because its proxy starts.

## Acceptance contract

Every adapter must provide a pinned version and, before a research campaign, a captured immutable image digest, reproducible configuration, startup/readiness/reset/stop procedures, explicit cache-key and directive behaviour, supported/unsupported phases, native evidence parser or explicit C/U limitation, controls, integration tests and regression fixtures.

| Adapter | Mechanism | Integration CI | Research capability status | Attachment evidence |
|---|---|---|---|---|
| NGINX | proxy_cache_lock / single cache-element population | Passed | E01–E10 pending | C/U only |
| Squid | collapsed_forwarding | Passed | E01–E10 pending | C/U pending native-log correlation |
| Trickster | basic/progressive collapsed forwarding | Passed (run [48073554118](https://github.com/trilochan-prabakar/REMNANT/actions/runs/48073554118)) | E01–E10 pending | C/U pending |

All three adapter smoke workflows have passed, but the Phase 1 capability registry remains a design baseline until exact versions/configurations pass actual coalescing and eligibility experiments. Trickster's tag is version-pinned; its immutable platform-specific image digest is not yet recorded. Use synthetic data and isolated lab traffic only.
