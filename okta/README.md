# Okta identity configuration

The Okta Terraform root manages directory objects and application access independently from the Microsoft Entra root.

## Scope

- OAuth 2.0 API Services integration using private-key JWT authentication
- User and group configuration based on the shared synthetic identity roster
- OIDC application configuration and group assignments
- Password, MFA and session policy configuration

## Engineering considerations

Keep Okta provider credentials and Terraform state separate from Entra. Review application assignments and policy scope before applying changes. Protect signing keys and tokens, and never commit credentials, state files or real employee data.
