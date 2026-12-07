# V4 examples

- `follower-revocation.yml` is a sanitized schema-v1 configuration example for a two-principal follower-revocation experiment.

Validate it from the repository root:

```bash
remnant-v4 validate-config --path examples/v4/follower-revocation.yml
```

The file contains only synthetic labels and state declarations. It contains no credentials, target URLs, or live service endpoints.
