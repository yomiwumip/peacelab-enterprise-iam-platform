# Implementation evidence

This directory organises visual evidence supporting the platform implementation. Evidence is most useful when it is shown beside the relevant technical explanation and identifies what the image demonstrates.

## Evidence areas

| Stage | Evidence area |
|---|---|
| 01–03 | Workstation tooling, repository structure and HR identity data |
| 04–07 | Entra service principal, users, groups, enterprise application and Conditional Access |
| 08–11 | Okta API Services integration, directory objects, OIDC application and policies |
| 12 | Joiner–Mover–Leaver lifecycle |
| 13 | GitHub Actions validation |
| 14–15 | Spacelift stack configuration, state workflow, pull-request plans and approvals |
| 16 | Employee Portal OIDC and PKCE |
| 17A | HR API registration and delegated `Employees.Read` permission |
| 17B | HR API token validation and access-control tests |

## Evidence conventions

Use descriptive filenames that identify the implementation stage and subject, for example:

- `step01-cli-tooling.png`
- `step05-entra-users.png`
- `step10-okta-oidc-app.png`
- `step13-github-actions-ci.png`
- `step14c-spacelift-pr-plan.png`
- `step17b-hr-api-token-validation.png`

Captions should state the technical point demonstrated. Keep evidence close to the relevant implementation guide rather than presenting screenshots as a substitute for code or explanation.

## Security

Only publish evidence that is appropriate for a public repository. Do not expose credentials, bearer tokens, private keys, client secrets, recovery codes, real employee information or confidential tenant details. Use synthetic identities and remove sensitive values from screenshots and logs.
