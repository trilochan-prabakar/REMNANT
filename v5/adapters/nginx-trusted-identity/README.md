# Nginx trusted-identity adapter

Experimental Nginx 1.30.8 treatment using the REMNANT synthetic identity authority.

## Flow

1. Runner registers a per-trial synthetic credential mapping through the origin control API.
2. Each protected request invokes an argument-free internal Nginx `auth_request` subrequest before cache lookup.
3. The internal subrequest validates the bearer credential against the registered mapping for the experiment ID. Nginx forwards the original protected request URI in the gateway-controlled `X-Remnant-Original-URI` header; the authority extracts the experiment ID from that header.
4. Nginx obtains canonical principal, tenant and plan response headers.
5. Nginx uses canonical tenant and plan values in the cache key and overwrites the corresponding context headers forwarded to the origin.
6. Invalid or unknown credentials are rejected before cache lookup and origin forwarding.

Client-supplied `X-Remnant-Context-*` values are claims only. They are not used for cache partitioning in this adapter.

## Routing invariant

Do not append query arguments to the `auth_request` URI. The Nginx auth-request module passes its configured URI as the subrequest URI; it does not split a `?query` suffix into the subrequest argument vector. The exact internal location must remain `/_remnant_auth`. The original protected URI is conveyed through `X-Remnant-Original-URI` instead.

The Go authority records one redacted authentication-decision event per resolved experiment. It records only decision/reason and never the bearer token. The protected origin event records whether an Authorization header was forwarded (boolean only).

## Boundaries

- Credentials and identities are synthetic and scoped to one in-memory experiment registration.
- The authority is a research harness component, not a production authentication service.
- The mapping is registered over the existing control plane; keep the control token private to the runner.
- The experiment does not claim general Nginx security or prove internal follower attachment.
- Identity registrations are intentionally isolated per experiment ID and cannot be overwritten during the process lifetime.

## Run

Use the V5 runner with a scenario that defines `identity_profile.mode: trusted_gateway` and a complete `identity_profile.credentials` mapping. The runner registers the mapping automatically before it dispatches the trial. The origin control URL must point to the origin control listener, and the Nginx proxy URL to this adapter.
