# PeaceLab Enterprise IAM Platform

Portfolio project demonstrating workforce identity lifecycle management across Microsoft Entra ID and Okta, Terraform, GitOps governance, OIDC sign-in and OAuth 2.0 API authorisation.

> **Status:** This repository foundation is being consolidated from earlier implementation records. Each capability will be labelled implemented and evidenced, documented but not independently re-verified, or planned. This repository alone does not prove a current production deployment.

## Objectives
- Manage joiner–mover–leaver (JML) lifecycle from a central HR-style employee roster.
- Provision identities and groups in Entra ID and Okta using Terraform.
- Isolate each identity provider's Terraform root and state.
- Use pull requests, automated validation, speculative plans and human-approved applies.
- Demonstrate OIDC sign-in for an employee portal and OAuth 2.0 delegated access to a protected HR API.

## Architecture

    HR employee roster (CSV)
             |                 |
         Entra ID             Okta
       Terraform root     Terraform root
       users/groups/apps  users/groups/OIDC
             |                 |
             +--- JML lifecycle+
                     |
              Employee Portal
              OIDC / PKCE sign-in
                     |
             OAuth 2.0 access token
               Employees.Read
                     |
                PeaceLab HR API
          JWT validation + authorisation

    GitHub PR -> Actions validation -> Spacelift plan
                                      -> human approval -> apply

The rendered data-flow image belongs at docs/architecture/iam-architecture-data-flow.png. The text diagram above is a fallback until that image is committed.

## Repository layout
- .github/workflows/ — CI validation
- docs/architecture/ — architecture and data flow
- docs/implementation/ — guided implementation chapters
- docs/images/ — sanitised evidence screenshots
- docs/security/ — security controls
- entra/ — Microsoft Entra Terraform root
- okta/ — Okta Terraform root
- employee-portal/ — OIDC / PKCE client
- hr-api/ — OAuth 2.0 protected Flask API
- tests/ — verification

## Implementation map

| Stage | Capability |
|---|---|
| 01–03 | Tooling, modular repository, HR CSV data model |
| 04–07 | Entra service principal, users, groups, enterprise app and Conditional Access |
| 08–11 | Okta API Services app, cross-IdP sync, OIDC app and policies |
| 12 | JML lifecycle testing |
| 13 | GitHub Actions validation |
| 14–15 | Spacelift remote state, speculative plans and approval gates |
| 15B | New employee hire through a pull request |
| 16 | Employee Portal OIDC sign-in with Python PKCE |
| 17A | HR API registration and delegated Employees.Read scope |
| 17B | Flask HR API token validation and authorisation |

The detailed guide must distinguish a recorded successful apply from a current live configuration.

## Engineering decisions
- **Single source of truth:** Entra and Okta roots consume the same HR-style CSV roster.
- **State isolation:** Entra and Okta use separate Terraform roots and state.
- **Least privilege:** provider identities receive only permissions required for managed resources.
- **Review before apply:** PR and CI checks precede a Spacelift plan and human approval.
- **API token validation:** check signature, issuer, audience, expiry and scope, then apply group authorisation.
- **No secrets in Git:** never commit keys, secrets, access tokens, state files or real employee data.

## Getting started
1. Read docs/architecture/README.md and docs/security/README.md.
2. Follow docs/implementation/README.md in sequence.
3. Review provider prerequisites before running Terraform.
4. Keep local variable files and credentials out of Git.
5. Run formatting and validation before planning:

       terraform fmt -recursive
       terraform -chdir=entra init -backend=false
       terraform -chdir=entra validate

6. Inspect the full plan. Validation passing does not mean an apply is safe.

## Security and safe use
This is a learning and portfolio project, not a turnkey production deployment. Use a non-production tenant and synthetic test identities. Review permissions, provider versions, Terraform plans and Conditional Access policies before applying. Conditional Access changes can lock administrators out; use emergency-access procedures and staged report-only testing. Never publish employee data, credentials or unredacted screenshots.

## Evidence
Screenshots belong in docs/images/ and must be sanitised, captioned and linked from the relevant chapter. Missing evidence must be marked outstanding, not represented by fabricated screenshots.

## Current limitations
- This repository is being populated from project notes and uploaded implementation records; it is not a verified export of the original Terraform working tree or every historic screenshot.
- Reconcile Terraform code and live resources before deployment.
- Historical apply evidence does not prove the tenant still has the same configuration.
- Tenant-specific secrets, state files, private keys and real HR records are intentionally excluded.

## License
MIT.

## Portfolio projects and evidence

- [Related PeaceLab IAM projects](projects/README.md) — JML/RBAC, cross-IdP federation and self-service access/drift detection.
- [Screenshot evidence index](docs/evidence/README.md) — stage mapping, naming convention and publication safety checks.
- [Architecture and data flow](docs/architecture/README.md) — platform components and trust boundaries.
- [Implementation roadmap](docs/implementation/README.md) — staged delivery from tooling through the protected HR API.
