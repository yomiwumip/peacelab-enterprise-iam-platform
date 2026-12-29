# Security design

## Identity and access management

- Apply least privilege to Entra service principals and Okta API clients.
- Keep privileged role and application assignments explicit and reviewable.
- Use just-in-time elevation where supported.
- Stage Conditional Access changes and maintain tested emergency-access procedures.

## Credentials and Terraform state

- Keep private keys, client secrets, bearer tokens, local environment files and Terraform state out of source control.
- Protect remote state with encryption, access controls, locking and audit logging.
- Prefer short-lived federation or asymmetric client authentication where supported.
- Rotate credentials and certificates in accordance with operational policy.

## Application and API security

- Validate token signature, issuer, audience and lifetime using trusted signing keys.
- Require the delegated `Employees.Read` scope.
- Apply group or role authorisation independently of token authentication.
- Do not log bearer tokens or expose unnecessary employee information.

## Change and operational safety

- Use a non-production tenant and synthetic identities for development.
- Inspect plans for destructive changes and unexpected scope.
- Test identity lifecycle outcomes and both permitted and denied API requests.
- Review screenshots and diagnostic output before making them public.
