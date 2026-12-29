# PeaceLab Enterprise IAM Platform

An enterprise identity engineering portfolio demonstrating workforce identity lifecycle management across Microsoft Entra ID and Okta, infrastructure as code, GitOps change control, federated application sign-in and protected API access.

## Solution overview

The platform uses a shared, synthetic HR-style employee roster to drive identity and group management across two identity providers. Terraform provides repeatable infrastructure configuration, while GitHub Actions and Spacelift support validation, review and controlled change delivery.

The application layer demonstrates an employee portal using OpenID Connect (OIDC) with PKCE and a Flask HR API protected by Microsoft Entra OAuth 2.0 access tokens.

## Architecture

```text
                 Synthetic HR employee roster
                           |
              +------------+------------+
              |                         |
        Microsoft Entra ID             Okta
        Terraform root              Terraform root
        Users / groups / apps       Users / groups / OIDC
              |                         |
              +------ Identity lifecycle+
                           |
                    Employee Portal
                    OIDC / PKCE
                           |
                 OAuth 2.0 access token
                    Employees.Read
                           |
                       HR API
             JWT validation and authorisation

        GitHub pull request -> Actions validation
                             -> Spacelift plan
                             -> approval -> apply
```

## Key engineering areas

- **Identity lifecycle:** HR-driven joiner, mover and leaver workflows using a consistent identity data model.
- **Microsoft Entra ID:** service-principal automation, users, groups, enterprise applications, API permissions and Conditional Access.
- **Okta:** API Services integration, private-key JWT authentication, OIDC applications, group assignments and sign-on policies.
- **Infrastructure as code:** separate Terraform roots and state boundaries for Entra ID and Okta.
- **GitOps and CI/CD:** pull-request review, automated formatting and validation, speculative plans and controlled applies.
- **Application identity:** OIDC authorisation-code flow with PKCE and OAuth 2.0 delegated API access.
- **API security:** access-token signature and claims validation, scope enforcement and group-based authorisation.

## Repository structure

| Path | Purpose |
|---|---|
| `.github/workflows/` | CI validation |
| `docs/architecture/` | Architecture and trust boundaries |
| `docs/implementation/` | Implementation sequence |
| `docs/security/` | Security design and operational safeguards |
| `docs/evidence/` | Implementation evidence index |
| `entra/` | Microsoft Entra Terraform configuration |
| `okta/` | Okta Terraform configuration |
| `employee-portal/` | OIDC / PKCE client |
| `apps/hr-api/` | Protected Flask API and client test |
| `tests/` | Verification approach |

## Implementation sequence

1. Workstation tooling and repository structure
2. HR roster and identity data model
3. Entra service principal, users, groups and application configuration
4. Okta API integration, users, groups, OIDC application and policies
5. Joiner–Mover–Leaver lifecycle scenarios
6. GitHub Actions validation
7. Spacelift remote state, planning and approval workflow
8. Employee Portal OIDC sign-in with PKCE
9. HR API registration and delegated `Employees.Read` permission
10. Flask API token validation and access control

## Validation

Run Terraform formatting and validation from the relevant root:

```bash
terraform fmt -recursive
terraform -chdir=entra init -backend=false
terraform -chdir=entra validate
```

Repeat for the Okta root after configuring the required provider and environment. Review the full Terraform plan before any apply. A successful format or validation check does not establish that a tenant deployment is safe or complete.

The API implementation and local test instructions are documented in [apps/hr-api](apps/hr-api/README.md).

## Security

Use a dedicated non-production tenant and synthetic identities. Keep credentials, private keys, access tokens, Terraform state and real employee information outside source control. Apply least privilege, review all infrastructure plans, and stage Conditional Access and privileged-access changes with a tested recovery path.

## Related PeaceLab projects

See [the IAM engineering portfolio](projects/README.md) for related work covering JML/RBAC, cross-identity-provider federation and self-service access governance.

## Evidence

Implementation evidence is organised by stage in [the evidence index](docs/evidence/README.md). Evidence should support the corresponding technical work and must not expose credentials or personal information.
