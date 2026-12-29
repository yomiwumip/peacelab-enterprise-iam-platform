# Architecture

## Design

The platform separates identity-provider configuration into two Terraform roots: Microsoft Entra ID and Okta. Both consume a common synthetic HR-style identity roster, while their state and provider credentials remain isolated.

GitHub pull requests provide change review. GitHub Actions runs repository and Terraform checks. Spacelift is used for remote state and plan/apply governance, with human review before infrastructure changes are applied.

## Identity and application flow

The Employee Portal uses the OpenID Connect authorisation-code flow with PKCE. The portal authenticates the user and obtains an access token for the HR API with the delegated `Employees.Read` permission.

The HR API acts as a resource server. It validates the access token's signature and claims, checks the required scope and applies group-based authorisation. An ID token is intended for the client application and must not be accepted as an API access token.

## Trust boundaries

- Entra and Okta have separate provider credentials and Terraform state.
- The HR roster contains synthetic identity data only.
- GitHub and Spacelift control infrastructure change delivery; they do not replace identity-provider authorisation.
- The API independently validates tokens and enforces its own access policy.

## Security considerations

Use least-privilege provider identities, protect remote state, review planned changes and stage Conditional Access policies. Keep all secrets and tenant-specific sensitive values outside the repository.
