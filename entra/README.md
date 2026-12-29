# Microsoft Entra ID — implementation runbook

This directory is the Terraform root for the Microsoft Entra ID side of the PeaceLab multi-IdP platform. It owns workforce identities, security groups, enterprise applications and the HR API registration. It is intentionally separate from the Okta root so that provider credentials, state and change approvals are isolated.

> Run commands from the repository root unless a command explicitly changes directory. Replace every `<...>` value with your own tenant-specific value. Never commit a real tenant secret, private key, access token, state file or employee record.

## 1. What this root manages

| Area | Terraform responsibility | Why it is managed here |
|---|---|---|
| Provider identity | Authenticates Terraform using a service principal | Avoids tying automation to an employee's interactive administrator session |
| Workforce users | Creates and updates users from the HR roster | Makes the roster the declarative input to identity lifecycle changes |
| Security groups | Maintains role and access groups | Separates identity creation from application authorisation |
| Enterprise application | Registers the Employee Portal and its service principal | Provides an OIDC client identity and tenant-side assignment boundary |
| HR API | Registers the resource application and delegated scope | Gives the API a distinct audience and permission contract |
| Conditional Access | Applies the documented authentication controls | Enforces stronger sign-in requirements at the identity-provider boundary |

The root is not a replacement for HR approval or access governance. A roster change is a proposed identity change; the pull request, plan review and controlled apply are the deployment controls.

## 2. Prerequisites

Install and verify the toolchain:

```bash
terraform version
az version
git --version
gh --version
```

Use the Terraform version pinned by the project and Spacelift stack (1.5.7 in the recorded implementation). Authenticate to the correct tenant:

```bash
az login --tenant <TENANT_ID>
az account show
```

If the tenant has no Azure subscription associated with it, use the recorded Entra-only login form:

```bash
az login --allow-no-subscriptions
```

The Entra provider manages directory objects; an Azure subscription is not required merely to administer Entra ID. Confirm the signed-in tenant before running any plan.

## 3. Provider authentication and least privilege

Terraform uses an Entra service principal rather than a personal administrator account. The provider credentials are supplied through environment variables or the remote runner's secret store.

```bash
export ARM_CLIENT_ID="<APPLICATION_CLIENT_ID>"
export ARM_CLIENT_SECRET="<CLIENT_SECRET_VALUE>"
export ARM_TENANT_ID="<DIRECTORY_TENANT_ID>"
```

For local shells, do not place these values in a committed `.tfvars` file. In Spacelift, create masked environment variables with the same names. Paste the **client secret value**, not the secret's identifier. An error such as `AADSTS7000215` commonly indicates that the wrong value was supplied or that the secret has expired.

The automation principal needs only the directory permissions required by the resources in this root. Where application registration is performed by Terraform, the recorded Phase 2 workflow grants `Application.ReadWrite.OwnedBy` and obtains administrator consent. Do not grant broad directory roles as a shortcut. Confirm the permission in the app registration's API permissions and verify the consent status before applying application-registration changes.

## 4. Understand the input data before changing identities

The HR roster is maintained in the repository under `entra/users.csv`; the YAML file is also used in the documented workflow, but the recorded Terraform implementation reads the CSV. This distinction matters: adding a person only to `users.yaml` does not provision that person if the Terraform expression is decoding `users.csv`.

Inspect the inputs:

```bash
sed -n '1,30p' entra/users.csv
sed -n '1,30p' entra/users.yaml
```

Check the CSV header and the attributes consumed by the Terraform configuration before adding a row. Preserve the existing column names and formatting. Use a synthetic identity in this public demonstration. The username is used as a stable key for `for_each`; this is safer than using a row index because inserting a new row does not shift every subsequent resource address.

Before committing a change, check for duplicate usernames and missing required attributes. The roster is an input contract: a malformed row can cause a plan failure or an incomplete identity update.

## 5. Format, initialise and validate

```bash
cd entra
terraform fmt -recursive
terraform init
terraform validate
terraform plan
```

What each command does:

- `fmt` normalises HCL formatting so changes remain readable and CI checks are deterministic.
- `init` downloads the provider and configures the backend for the current execution context.
- `validate` checks Terraform syntax and internal configuration consistency; it does not prove that the caller has sufficient directory permissions.
- `plan` compares the declared configuration with the current state and proposes creates, updates and deletes. Review every destructive action before approval.

Do not run `terraform apply` locally against a production tenant if the stack is governed by Spacelift. The intended workflow is a reviewed pull request followed by a reviewed remote plan and explicit human confirmation.

## 6. User provisioning and group-based RBAC

User resources are derived from the roster using `csvdecode` and `for_each`. The stable username key gives each user a predictable Terraform address. Group membership is managed separately so that access can be reasoned about as a role assignment rather than inferred from a person's display name.

For a joiner, add the synthetic employee to the CSV with the required attributes, then review the plan. Confirm that the plan creates the expected user and only the intended group memberships. For a mover, change the role or department attributes that drive group mapping; verify that obsolete memberships are removed and new memberships are added. For a leaver, follow the deprovisioning behaviour in the Terraform code and confirm that access is revoked as intended.

Do not infer successful provisioning from a green Terraform run alone. Verify the user object and group memberships in Entra admin centre or Microsoft Graph after the controlled apply.

## 7. Employee Portal OIDC application (Phase 2)

The Employee Portal is registered as an OIDC client in the Entra root. The Terraform application resources create the app registration and tenant service principal. The portal uses the authorisation-code flow with PKCE; the browser-facing client must not contain a client secret.

The recorded implementation also assigns the enterprise application to the `PeaceLab Synced Users` group and grants the client the delegated `User.Read` permission. After the app registration is applied:

1. Open **Entra ID → Enterprise applications → PeaceLab Employee Portal**.
2. Check **Users and groups** and confirm the intended group assignment.
3. Open **Permissions** / **API permissions** on the app registration.
4. Confirm the delegated `User.Read` permission and administrator consent where required.
5. Run the sign-in client described in [Employee Portal](../employee-portal/README.md).
6. Inspect the returned ID token claims. Check issuer, audience, tenant and object identifiers; do not paste tokens into tickets or commit them.

An ID token proves authentication to the client. It is not a bearer token for the HR API.

## 8. HR API application registration (Phase 2)

The HR API is a separate resource application. Its app registration defines the API audience and the delegated `Employees.Read` scope. The Terraform configuration also creates the service principal and exposes the client ID through the output used by the local API configuration.

After applying the registration:

1. Locate the PeaceLab HR API app registration.
2. Confirm the Application ID URI matches the value used by the API configuration.
3. Confirm the delegated scope is named `Employees.Read` and is enabled.
4. Confirm the Employee Portal client requests that scope.
5. Grant admin consent if the tenant policy or application setup requires it.
6. Use an access token issued for the HR API as the API bearer token.

The API must validate signature, issuer, audience and expiry, then enforce scope and group authorisation. Merely having a validly signed token is not sufficient.

## 9. Spacelift GitOps workflow

The recorded Entra stack is named `peacelab-entra`, uses the `main` branch and the `entra` project root, with additional tracked globs for `entra/users.yaml` and `entra/users.csv`. The Terraform version is 1.5.7. Autodeploy is disabled, secret masking is enabled, and the stack is protected from accidental deletion.

For each change:

1. Create a feature branch.
2. Edit the roster or Terraform files.
3. Run formatting and validation locally.
4. Commit and push the branch.
5. Open a pull request and inspect the GitHub Actions checks.
6. Review the Spacelift proposed run and its resource diff.
7. Merge only after review.
8. Open the tracked run on `main`, inspect the plan again and use the manual confirmation gate.
9. Verify the resulting identity and group state in Entra.

A successful plan is not an applied change. A successful apply is not proof of correct business access; verify the actual directory objects.

## 10. Troubleshooting

| Symptom | Likely cause | Response |
|---|---|---|
| `AADSTS7000215` | Secret ID pasted instead of secret value, expired secret, or wrong client ID | Generate/confirm the secret value and update the masked runner variable |
| No user appears in the plan | CSV not changed, wrong working directory, or Terraform reads a different file | Confirm the root and inspect the CSV path referenced by the Terraform code |
| YAML edit produces no user | Current resource expression reads CSV | Update the CSV source actually consumed by Terraform; keep YAML consistent if the workflow requires both |
| Application resource denied | Missing directory permission or admin consent | Verify the automation principal's least-privilege permission and consent |
| Unexpected group removal | Input attributes changed the RBAC mapping | Compare old and new roster values and inspect every membership diff before apply |
| Local state/backend conflict | Wrong backend context or stale local setup | Reinitialise only after confirming the intended backend; do not delete remote state to clear an error |

## 11. Related implementation guides

- [Phase 1 end-to-end implementation](../README.md)
- [Phase 2 GitOps, OIDC and HR API guide](../docs/implementation/phase-2.md)
- [Okta implementation](../okta/README.md)
- [Employee Portal](../employee-portal/README.md)
- [HR API](../hr-api/README.md)
- [Security design](../docs/security/README.md)
