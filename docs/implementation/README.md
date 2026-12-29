# Implementation guides

The implementation documentation preserves the original Phase 1 and Phase 2 engineering sequence, including Terraform examples, CLI commands, portal configuration, validation, deployment workflow and troubleshooting.

## Phase 1 — Multi-IdP IAM foundation

The [main project README](../../README.md) contains the complete Phase 1 walkthrough:

1. Workstation and CLI tooling
2. Modular repository architecture
3. HR CSV source of truth
4. Entra service principal and Microsoft Graph permissions
5. Entra user provisioning with `csvdecode` and `for_each`
6. Department security groups and RBAC
7. Enterprise application and Conditional Access
8. Okta API Services app with Private Key JWT
9. Cross-IdP user and group synchronisation
10. Okta OIDC application and assignments
11. Okta password, MFA and session policies
12. Joiner–Mover–Leaver lifecycle tests
13. GitHub Actions validation
14. Spacelift GitOps, remote state and manual approval

It also covers day-two JML operations, architecture decisions and security controls.

## Phase 2 — GitOps, OIDC and protected API

Follow the [Phase 2 implementation guide](phase-2.md):

15. Entra Spacelift stack, state migration and environment configuration
15B. End-to-end employee hire through GitHub PR and both Spacelift stacks
16. Employee Portal OIDC sign-in using MSAL and PKCE
17A. HR API registration and delegated `Employees.Read` scope
17B. Flask API access-token validation and group-based authorisation

## Application implementation

- [HR API source and local run instructions](../../apps/hr-api/README.md)
- [HR API Python implementation](../../apps/hr-api/api.py)
- [MSAL API client and negative ID-token test](../../apps/hr-api/call_api.py)

## Execution approach

For each stage, follow the objective, prerequisites, exact commands and code, then validate the result. Review Terraform plans before applying. Use non-production tenants and synthetic identities. Keep tenant secrets, private keys, bearer tokens and Terraform state outside Git.

The guides document the recorded implementation and provide reproducible steps. A command should only be described as currently passing when it has been run against the current checkout and environment.
