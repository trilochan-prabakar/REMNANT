# REMNANT V5 Proxy Adapters

Adapters are version- and configuration-specific. A directory is not considered validated merely because its proxy starts.

## Acceptance contract

Every adapter must provide a pinned version/image digest, reproducible configuration, startup/readiness/reset/stop procedures, explicit cache-key and directive behaviour, supported/unsupported phases, native evidence parser or explicit C/U limitation, controls, integration tests and regression fixtures.

| Adapter | Mechanism | Status | Attachment evidence |
|---|---|---|---|
| NGINX | proxy_cache_lock / single cache-element population | CI route smoke passed; E01–E10 validation pending | C/U only |
| Squid | collapsed_forwarding | Initial lab implementation; CI validation pending | C/U pending native-log correlation |
| Trickster | basic/progressive collapsed forwarding | Planned | Pending |

The Phase 1 capability registry remains a design baseline until exact versions/configurations pass the integration matrix. Use synthetic data and isolated lab traffic only.
