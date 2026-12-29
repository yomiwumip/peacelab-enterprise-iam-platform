# Verification

Verification covers infrastructure configuration, identity lifecycle behaviour and application access control.

## Infrastructure checks

- Terraform formatting and validation for each provider root
- Review of planned resource changes before apply
- CI workflow results for pull requests

## Identity lifecycle checks

- Joiner: expected user and group provisioning
- Mover: expected group and access changes
- Leaver: expected access removal and account deactivation
- Cross-provider identity and group consistency

## Application security checks

- Successful OIDC sign-in using PKCE
- Valid API access token with `Employees.Read`
- Rejection of expired, malformed or incorrectly issued tokens
- Rejection of tokens with the wrong audience
- Rejection when the required scope is absent
- Rejection when the caller is outside the permitted group

Use synthetic identities and test data. Record actual test output with the environment and date; do not describe a test as passed unless it has been run.
