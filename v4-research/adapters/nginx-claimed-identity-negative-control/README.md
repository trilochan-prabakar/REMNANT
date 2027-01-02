# Nginx claimed-identity negative control

**UNSAFE LAB NEGATIVE CONTROL ONLY — NOT A DEPLOYMENT EXAMPLE.**

This isolated Nginx 1.30.8 treatment intentionally uses client-claimed tenant and plan headers in its cache key while retaining the synthetic authentication gateway.

## Deliberate treatment difference

- Every protected request still passes through the internal `auth_request` check.
- The authority returns canonical principal, tenant and plan; those authenticated values overwrite the context headers sent to the origin.
- Authorization is stripped before the protected origin request.
- **Only the cache key is deliberately wrong:** it uses `$http_x_remnant_context_tenant` and `$http_x_remnant_context_plan`, which are caller-controlled claims.

For I06, the leader authenticates as tenant A and claims tenant A. The follower authenticates as tenant B but also claims tenant A. Their claim-derived cache keys collide while the origin representation is tenant-specific. The runner dispatches the leader first and waits for its origin request before launching followers; T0 holds response headers until followers have started. This is a controlled synthetic negative control, not proof of behavior in any external deployment.

## Safety and limits

- Run only in the isolated REMNANT lab with synthetic credentials and canary data.
- Do not copy this configuration into production or treat it as a recommended pattern.
- Authentication is retained; this control isolates the cache-key source as the intended treatment difference.
- Results characterize this pinned Nginx configuration and harness schedule only.
- Matching responses or origin identifiers do not prove internal follower attachment.
