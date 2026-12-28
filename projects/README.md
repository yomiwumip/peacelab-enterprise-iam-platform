# PeaceLab IAM engineering portfolio

This repository is the consolidated portfolio entry point for the PeaceLab identity engineering work. It links the related projects and records the end-to-end Entra ID, Okta, Terraform, CI/CD and application-security implementation.

## Related projects

| Project | Focus | Repository |
|---|---|---|
| Enterprise IAM Platform | Entra ID + Okta, identity lifecycle, application registrations, OIDC/OAuth 2.0, employee portal and protected HR API | [peacelab-enterprise-iam-platform](https://github.com/yomiwumip/peacelab-enterprise-iam-platform) |
| Terraform IAM JML and RBAC | HR-driven joiner/mover/leaver automation, Entra/Okta access and role-based access controls | [terraform-iam-jml-rbac](https://github.com/PeaceLabportal/terraform-iam-jml-rbac) |
| Cross-IdP Federation and Zero Trust | Entra ID and Okta federation, SAML/OIDC, Conditional Access and authentication hardening | [terraform-cross-idp-federation-zero-trust](https://github.com/PeaceLabportal/terraform-cross-idp-federation-zero-trust) |
| Self-Service Access and Drift Detection | Pull-request access requests, privileged access eligibility, approvals and configuration drift | [terraform-self-service-access-drift-detection](https://github.com/PeaceLabportal/terraform-self-service-access-drift-detection) |

## Main implementation work represented here

1. **Identity data and lifecycle:** synthetic HR roster, deterministic identity keys, user and group provisioning, and joiner/mover/leaver scenarios.
2. **Microsoft Entra ID:** service-principal automation, users, groups, enterprise applications, delegated API permissions and Conditional Access controls.
3. **Okta:** API Services integration using private-key JWT, directory and group synchronisation, OIDC application configuration and sign-on policies.
4. **Cross-identity-provider integration:** synchronised identity populations and consistent group-based access.
5. **GitHub Actions:** formatting, validation and infrastructure checks.
6. **Spacelift GitOps:** separate Entra and Okta stacks, remote state workflows, speculative PR plans and manual apply approval.
7. **Employee Portal:** Python OIDC sign-in using the authorisation-code flow with PKCE.
8. **HR API:** OAuth 2.0 access-token validation and authorisation using the Employees.Read scope and group membership.
9. **Verification:** lifecycle and API security tests, including authorised and rejected requests.

## Evidence and implementation status

The project record contains completed and in-progress stages. Each README should distinguish:
- implemented and verified;
- configured but awaiting final verification;
- planned or not yet deployed.

Do not infer that a resource is currently deployed merely because its Terraform configuration or implementation guide exists. Do not publish tenant secrets, private keys, access tokens, Terraform state, real employee data or unredacted sensitive identifiers.

## Screenshot evidence

The original screenshot set is catalogued in [the evidence index](../docs/evidence/README.md). Original upload timestamps are retained in the catalogue so evidence can be mapped back to the implementation chronology.
