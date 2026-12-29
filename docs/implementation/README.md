# Implementation guide

The implementation is organised in the sequence below. Each stage should be read with its corresponding configuration, verification output and supporting evidence.

1. Workstation and CLI tooling
2. Repository structure and Terraform root separation
3. HR identity data model
4. Entra service principal and permissions
5. Entra user provisioning
6. Entra security groups and role mapping
7. Entra enterprise application and Conditional Access
8. Okta API Services application and private-key JWT
9. Cross-provider identity and group synchronisation
10. Okta OIDC application and assignments
11. Okta authentication policies
12. Joiner–Mover–Leaver lifecycle scenarios
13. GitHub Actions validation
14. Spacelift remote state and approval workflow
15. Entra GitOps stack and controlled apply
15B. New employee hire through a pull request
16. Employee Portal OIDC sign-in with Python PKCE
17A. HR API registration and delegated `Employees.Read` permission
17B. Flask HR API token validation and authorisation

## Working method

For each stage, establish the objective, prerequisites and design decisions; implement the configuration; run the relevant validation; inspect the result; and record any limitations or follow-up work. Do not treat a configuration file or a successful syntax check as proof of a completed tenant deployment.
