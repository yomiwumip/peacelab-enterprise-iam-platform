# PeaceLab enterprise IAM platform — architecture and data flow

**Architecture view:** the diagram below shows the major platform components and the controlled path from workforce data to identity-provider resources and employee-facing applications.

![PeaceLab Enterprise IAM Platform architecture](../images/enterprise-iam-platform-architecture.png)

> The diagram is the high-level view. The sections below describe the trust boundaries, state separation, execution sequence and partial-failure behaviour in more detail.

## 1. Architecture objective

The platform demonstrates repeatable Joiner–Mover–Leaver (JML) identity lifecycle management across Microsoft Entra ID and Okta. Workforce identity attributes are represented as version-controlled data. Terraform converts the declared data into provider-specific directory resources. GitHub provides change history and review, GitHub Actions validates repository changes, and Spacelift provides remote execution, state and a manual apply boundary.

The design deliberately separates the two identity providers. A shared business input does not mean the providers share credentials or Terraform state. Each provider is an independent control plane with its own authentication and deployment result.

## 2. Logical components

| Component | Role | Trust boundary |
|---|---|---|
| HR roster (`entra/users.csv`) | Synthetic workforce source data | Reviewed source-control change |
| Terraform Entra root | Entra users, groups and application resources | Entra service principal and Entra state |
| Terraform Okta root | Okta users, groups, applications and policies | Okta API Services integration and Okta state |
| GitHub | Version control, branch protection and pull-request review | Repository identity and permissions |
| GitHub Actions | Formatting, validation and repository checks | CI runner and repository secrets |
| Spacelift | Remote Terraform runs, state and approval gate | Stack credentials, workspace and manual confirmation |
| Employee Portal | OIDC client using authorisation code + PKCE | Browser/client boundary |
| HR API | Protected resource server | Access-token validation and API authorisation |

## 3. Identity lifecycle data flow

The lifecycle begins with a proposed change to the HR roster. A pull request records the intended change and makes the diff reviewable. The Terraform roots evaluate the data and produce plans. The Entra and Okta plans are independent; each must be reviewed and applied through its own controlled run.

```mermaid
flowchart TD
    HR[HR roster change] --> PR[Feature branch and pull request]
    PR --> CI[GitHub Actions: format and validate]
    CI --> Review[Human review of source diff]
    Review --> EPlan[Spacelift Entra plan]
    Review --> OPlan[Spacelift Okta plan]
    EPlan --> EApprove[Manual Entra approval]
    OPlan --> OApprove[Manual Okta approval]
    EApprove --> Entra[Microsoft Entra ID]
    OApprove --> Okta[Okta]
    Entra --> Verify[Verify users, groups and app access]
    Okta --> Verify
```

The design does not assume atomic deployment across providers. If the Entra apply succeeds and the Okta apply fails, the system is in a partial-completion state. The operator must investigate and reconcile the provider that failed; a successful run in one IdP is not evidence that the other IdP is correct.

## 4. Terraform root and state separation

The repository contains separate provider roots. The Entra root manages Microsoft directory objects and app registrations. The Okta root manages Okta directory objects, OIDC application configuration and sign-on policies.

Separate roots provide:

- Different provider authentication mechanisms.
- Separate remote state and state locking boundaries.
- Smaller plans with clearer ownership.
- Independent approval and recovery paths.
- Reduced blast radius when a provider credential or configuration is compromised.

Never copy one provider's state into the other root. Do not commit local state or plan files.

## 5. GitOps deployment path

A normal change follows this sequence:

1. Create a feature branch from the current main branch.
2. Change the roster or Terraform code.
3. Run local formatting and validation.
4. Commit and push the branch.
5. Open a pull request.
6. Wait for required GitHub Actions checks.
7. Review the source diff and proposed Terraform changes.
8. Merge the approved pull request.
9. Review the Spacelift tracked run against main.
10. Manually confirm the plan after checking creates, updates, replacements and deletes.
11. Verify the actual identity-provider objects after apply.

In the recorded Phase 2 setup, the Entra Spacelift stack is named `peacelab-entra`, uses the `entra` project root and Terraform 1.5.7. Additional tracked globs include `entra/users.yaml` and `entra/users.csv`. Autodeploy is disabled and secret masking is enabled. The manual confirmation is an intentional separation-of-duties control.

## 6. Employee Portal and HR API trust flow

Phase 2 adds an OIDC client and an OAuth 2.0 resource server.

```mermaid
sequenceDiagram
    participant User
    participant Portal as Employee Portal (MSAL)
    participant Entra as Microsoft Entra ID
    participant API as PeaceLab HR API
    User->>Portal: Start sign-in
    Portal->>Entra: Authorisation request + PKCE challenge
    Entra-->>User: Authenticate user
    Entra-->>Portal: Authorisation code
    Portal->>Entra: Exchange code + PKCE verifier
    Entra-->>Portal: ID token and client tokens
    Portal->>Entra: Request HR API Employees.Read scope
    Entra-->>Portal: HR API access token
    Portal->>API: GET /employees + Bearer access token
    API->>Entra: Retrieve signing metadata/JWKS as needed
    API-->>Portal: Protected response or 401/403
```

The ID token is intended for the OIDC client and proves authentication. The access token is intended for the API and conveys delegated permission. The API validates the access token's signature, issuer, audience and lifetime before enforcing `Employees.Read` and authorised group membership.

## 7. Control points and failure handling

| Control point | What it proves | What it does not prove |
|---|---|---|
| CI succeeds | Code passes configured automated checks | Tenant permissions or business correctness |
| Terraform plan succeeds | Provider can calculate a proposed change | The change is safe or approved |
| Manual apply succeeds | Terraform submitted the declared change | The right users/groups were created |
| User exists in Entra | Entra object was provisioned | Okta is in sync or app access is correct |
| OIDC sign-in succeeds | User authenticated to the portal | User may call the HR API |
| API returns 200 | Request passed token and authorisation checks | Every other endpoint is secure |

When a provider run fails, preserve the failed plan/log context, identify whether the failure is authentication, permission, state or resource configuration, and rerun only after correcting the root cause. Avoid destructive state operations as a first response.

## 8. Security boundaries

- Workforce input is synthetic and reviewed through source control.
- Provider secrets remain in masked runner variables or an approved secret store.
- Entra and Okta use different automation identities.
- Pull-request review and manual apply provide separation of duties.
- OIDC uses PKCE for the browser-facing public client.
- API access requires an API-audience access token, delegated scope and group authorisation.
- Signing keys are discovered through the issuer's published metadata/JWKS endpoint rather than hard-coded as a single permanent key.

See [security design](../security/README.md) for the control rationale and [implementation guides](../implementation/README.md) for the ordered build procedure.
