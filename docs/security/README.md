# Security guidance

## Identity and access
- Apply least privilege to Terraform service principals and Okta API Services clients.
- Keep privileged role and app-role assignments explicit and reviewed.
- Use just-in-time elevation where available.
- Test Conditional Access in report-only mode and retain emergency-access procedures.

## Secrets and state
- Never commit private keys, client secrets, bearer tokens, .env files, Terraform state or real HR data.
- Store state remotely with encryption, access controls, locking and audit logging.
- Prefer short-lived federation or asymmetric client authentication where supported.
- Rotate credentials and certificates.

## API security
- Validate JWT signature against trusted signing keys and enforce issuer, audience and expiry.
- Require Employees.Read and apply group/role authorisation separately.
- Do not log tokens or expose unnecessary employee data.

## Operational safety
- Use a non-production tenant and synthetic identities.
- Inspect plans before apply; review destructive changes and blast radius.
- Stage Conditional Access and privileged-access changes.
- Redact screenshots and test output before publishing.
