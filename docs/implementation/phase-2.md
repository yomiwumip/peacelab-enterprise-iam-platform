# Phase 2 — GitOps delivery, OIDC sign-in and protected HR API

This guide extends the Phase 1 multi-identity-provider platform. It follows the recorded implementation sequence: Spacelift-managed Entra delivery, an end-to-end employee hire, OIDC authentication, API registration and OAuth 2.0 resource-server protection.

Use your own tenant and application values. Never copy secrets, tenant identifiers or real employee details into this public repository.

## Prerequisites

- Phase 1 repository and Terraform roots are available locally.
- Git, GitHub CLI (`gh`), Terraform 1.5.7, Azure CLI and Python are installed.
- The Entra and Okta Spacelift stacks are connected to the repository.
- The stacks use manual approval (`Autodeploy = Off`) and secret masking.
- Entra and Okta credentials are configured in Spacelift, not committed to Git.
- The HR roster contains synthetic test identities only.

Confirm your working directory and tools:

```bash
pwd
git status
git --version
gh --version
terraform version
az version
python --version
```

---

## Step 15 — Move Microsoft Entra ID into Spacelift GitOps

### Objective

Move the Entra Terraform root into a Spacelift-managed workflow with remote state, pull-request plans, secret masking and an explicit approval gate.

### 15.1 Create the stack

In Spacelift:

1. Open **Stacks** and create a stack named `peacelab-entra` in the `root` space.
2. Connect the PeaceLab GitHub repository and select branch `main`.
3. Set **Project root** to `entra`.
4. Add `entra/users.yaml` and `entra/users.csv` to **Additional project globs** so changes to the identity source files trigger the stack.
5. Select Terraform and set the project version to `1.5.7`.
6. Enable managed state and secret masking.
7. Keep **Autodeploy** off. Enable protection from accidental stack deletion.
8. Leave optional hooks and cross-space roles empty unless the deployment design requires them.
9. Complete the wizard and verify the stack summary.

### 15.2 Configure Entra environment variables

Find the service principal application ID:

```bash
az login --allow-no-subscriptions
az ad app list --query "[].{displayName:displayName,appId:appId}" -o table
```

Copy the application (client) ID from the correct Terraform app registration. A client-secret **Value** is only displayed when the secret is created; the Secret ID is not usable as a password.

Configure these variables in **peacelab-entra → Environment**:

| Name | Value source | Secret |
|---|---|---|
| `ARM_CLIENT_ID` | Terraform service principal application ID | On |
| `ARM_CLIENT_SECRET` | Client-secret Value | On |
| `ARM_TENANT_ID` | Your Entra tenant ID | Off |
| `TF_VAR_tenant_id` | Same tenant ID | Off |
| `TF_VAR_domain_name` | Your verified tenant domain | Off |

Do not paste values into GitHub, README files or screenshots. If authentication returns `AADSTS7000215`, verify that the configured value is the secret Value, not the Secret ID; rotate the secret if its value is no longer available.

### 15.3 Import existing state and verify the stack

If the Entra root already has local state, follow Spacelift's state-import workflow for the existing `entra/terraform.tfstate`. Lock the stack before importing and follow the Spacelift import procedure so existing resources are adopted rather than recreated. Do not commit the state file.

After import, verify the stack's state and resource inventory. Trigger a plan and inspect the proposed changes. Do not approve an unexpected create, update or delete.

### 15.4 GitOps operating sequence

For subsequent changes:

```bash
git checkout main
git pull origin main
git checkout -b <change-branch>
# Edit the required Terraform or roster files.
terraform fmt -recursive
terraform -chdir=entra init -backend=false
terraform -chdir=entra validate
git add .
git commit -m "Describe the Entra change"
git push -u origin <change-branch>
gh pr create --fill
gh pr checks --watch
```

After checks pass:

```bash
gh pr merge --merge --delete-branch
git pull origin main
```

Open **Spacelift → peacelab-entra → Tracked runs**, inspect the merge run and its plan, then select **Confirm** only when the plan is correct. Wait for **FINISHED** and verify the resulting Entra resources.

The recorded implementation resolved an invalid client-secret configuration and confirmed the stack's manual approval workflow. Keep that operational lesson in mind: a successful plan does not mean authentication or apply has completed.

---

## Step 15B — End-to-end employee hire through a pull request

### Objective

Demonstrate that one controlled HR roster change can provision an employee in both Entra ID and Okta, with CI checks, Spacelift plans and human approval.

### 15B.1 Start from main

```bash
git checkout main
git pull origin main
git checkout -b hire-new-employee
```

### 15B.2 Understand the source-of-truth files

The recorded Jordan Lee demonstration exposed an important data-model detail: the Terraform configuration reads `entra/users.csv` for the user collection. Adding a person only to `entra/users.yaml` produced a zero-change plan because the CSV remained the effective source for provisioning.

Inspect both files before editing:

```bash
cat entra/users.csv
tail -n 15 entra/users.yaml
```

Add the new synthetic employee to the CSV using the exact existing header and column order. The historic demonstration used Jordan Lee, in Security, as a Cloud Security Engineer. Use a synthetic identity if reproducing the exercise.

Check the change:

```bash
git diff -- entra/users.csv entra/users.yaml
```

### 15B.3 Commit and open the pull request

```bash
git add entra/users.csv entra/users.yaml
git commit -m "Hire a new employee"
git push -u origin hire-new-employee
gh pr create --fill
gh pr checks --watch
```

If the YAML file is not part of the actual source-of-truth workflow, do not add an unnecessary change to it; keep the CSV and Terraform data contract consistent.

### 15B.4 Review the plans and apply

Confirm the PR checks for both roots and the Spacelift PR plans. The recorded Jordan Lee example expected Entra to add a generated password, user and group membership, and Okta to add the password and user. The exact resource delta depends on the current configuration and must be inspected rather than assumed.

Merge only after the plan is understood:

```bash
gh pr merge --merge --delete-branch
git pull origin main
```

In Spacelift, open the new tracked run for **peacelab-entra** and **peacelab-okta** separately. Inspect each plan, select **Confirm** at each manual approval gate, and wait for both runs to reach **FINISHED**.

### 15B.5 Verify the identity outcome

In Microsoft Entra admin center:

1. Open **Identity → Users** and locate the new employee.
2. Open the employee's **Groups** tab.
3. Verify expected assigned and dynamic group memberships.

In Okta Admin Console:

1. Open **Directory → People** and locate the employee.
2. Confirm the account is active.
3. Open **Directory → Groups** and verify the expected department/security group rule assignment.

The end-to-end result is complete only when both identity-provider runs have finished and the resulting users and memberships have been checked.

---

## Step 16 — OIDC sign-in with Microsoft Entra ID and PKCE

### Objective

Register the PeaceLab Employee Portal as an Entra public client and use OpenID Connect to authenticate an assigned employee. Inspect the ID token claims returned to the client.

### 16.1 Grant the Terraform identity the required application ownership permission

The recorded implementation used the Microsoft Graph application permission `Application.ReadWrite.OwnedBy`, rather than the broader `Application.ReadWrite.All`.

Find the Terraform service principal app ID:

```bash
APP_ID=$(az ad app list --display-name "sp-terraform-PeaceLab-entra" --query "[0].appId" -o tsv)
echo "$APP_ID"
```

Add and grant the permission (Microsoft Graph application ID shown below is the Microsoft-published identifier):

```bash
az ad app permission add --id "$APP_ID" \
  --api 00000003-0000-0000-c000-000000000000 \
  --api-permissions 18a4783c-866b-4cc7-a460-3d5e5662c884=Role
az ad app permission admin-consent --id "$APP_ID"
az ad app permission list --id "$APP_ID" -o table
```

Alternatively, use **Entra admin center → App registrations → Terraform service principal → API permissions → Add a permission → Microsoft Graph → Application permissions**. Add `Application.ReadWrite.OwnedBy`, then grant admin consent.

### 16.2 Register the Employee Portal in Terraform

Create a feature branch:

```bash
git checkout main && git pull origin main
git checkout -b oidc-portal-app
```

In `entra/apps.tf`, define the Employee Portal application and service principal. Preserve existing resources and permissions; do not replace the whole file if it already contains other app registrations.

The application configuration should include:

- Single-tenant audience: `AzureADMyOrg`
- Security-group claims in the ID token
- Public-client redirect URI `http://localhost`
- Optional email ID-token claim
- Delegated Microsoft Graph `User.Read` permission
- Service principal with `app_role_assignment_required = true`
- Current Terraform identity as application owner

The original implementation used the AzureAD data sources to resolve the Microsoft Graph application and the `User.Read` scope ID rather than hardcoding the scope GUID. It exposed the portal client ID through `entra/outputs.tf`:

```hcl
output "employee_portal_client_id" {
  description = "Client ID of the PeaceLab Employee Portal OIDC application"
  value       = azuread_application.employee_portal.client_id
}
```

### 16.3 Validate and deploy

```bash
terraform fmt -recursive
terraform -chdir=entra init -backend=false
terraform -chdir=entra validate
git add entra/apps.tf entra/outputs.tf
git commit -m "Step 16: PeaceLab Employee Portal OIDC registration"
git push -u origin oidc-portal-app
gh pr create --fill
gh pr checks --watch
```

After checks pass:

```bash
gh pr merge --merge --delete-branch
git pull origin main
```

Open **Spacelift → peacelab-entra → Tracked runs**, inspect the plan, confirm the approved run and wait for **FINISHED**.

### 16.4 Assign the employee group and grant consent

In Entra admin center:

1. Open **Identity → Applications → Enterprise applications → PeaceLab Employee Portal**.
2. Select **Users and groups → Add user/group**.
3. Select the intended enabled-user group (the recorded implementation used **PeaceLab Synced Users**).
4. Assign the group.

Because `app_role_assignment_required = true`, users who are not assigned to the enterprise application cannot sign in.

Grant tenant-wide admin consent for `User.Read` under **App registrations → PeaceLab Employee Portal → API permissions**. Alternatively:

```bash
PORTAL_CLIENT_ID=$(az ad app list --display-name "PeaceLab Employee Portal" --query "[0].appId" -o tsv)
az ad app permission admin-consent --id "$PORTAL_CLIENT_ID"
```

### 16.5 Build and run the Python MSAL client

Create the application folder and virtual environment:

```bash
mkdir -p apps/oidc-signin
cd apps/oidc-signin
python -m venv .venv
source .venv/Scripts/activate
pip install msal
```

On macOS/Linux, activate with `source .venv/bin/activate`. In VS Code, select the interpreter inside this project's `.venv` if Pylance cannot resolve `msal`.

Create `apps/oidc-signin/signin.py`:

```python
import json
import os
import sys

import msal

client_id = os.environ.get("PEACELAB_CLIENT_ID")
tenant_id = os.environ.get("PEACELAB_TENANT_ID")

if not client_id or not tenant_id:
    print("Set PEACELAB_CLIENT_ID and PEACELAB_TENANT_ID first.")
    sys.exit(1)

authority = f"https://login.microsoftonline.com/{tenant_id}"
app = msal.PublicClientApplication(client_id=client_id, authority=authority)
result = app.acquire_token_interactive(scopes=["User.Read"])

if "id_token_claims" not in result:
    print("Sign-in failed:", result.get("error"), result.get("error_description"))
    sys.exit(1)

print("\n=== Sign-in successful: decoded ID token claims ===")
print(json.dumps(result["id_token_claims"], indent=2))
```

Return to the repository root and set the non-secret application identifiers:

```bash
export PEACELAB_CLIENT_ID=$(az ad app list --display-name "PeaceLab Employee Portal" --query "[0].appId" -o tsv)
export PEACELAB_TENANT_ID="<your-tenant-id>"
python signin.py
```

The browser opens for an assigned test employee. After successful sign-in, inspect claims such as `iss`, `aud`, `oid`, `tid`, `email` or `preferred_username`, and `groups`. Do not publish a real token or personal claims.

Commit the client without its virtual environment:

```bash
deactivate
cd ../..
grep -qxF '.venv/' .gitignore || echo '.venv/' >> .gitignore
git checkout -b oidc-signin-script
git add .gitignore apps/oidc-signin/signin.py
git commit -m "Step 16: Add Python OIDC PKCE sign-in client"
git push -u origin oidc-signin-script
gh pr create --fill
gh pr checks --watch
```

Merge after checks pass and review the Spacelift run if the app registration or Terraform configuration changed.

### OIDC and PKCE flow

1. MSAL creates a high-entropy PKCE verifier and its SHA-256 challenge.
2. The browser is redirected to Entra ID with the client ID, redirect URI, requested scopes and challenge.
3. Entra authenticates the user and checks enterprise-app assignment.
4. Entra returns a short-lived authorisation code to the local redirect listener.
5. MSAL redeems the code with the original verifier.
6. The client receives and validates the ID token and exposes its claims to the application.

PKCE protects the authorisation code from being redeemed by an interceptor that does not possess the verifier. The client is public and does not need a client secret.

---

## Step 17A — Register the PeaceLab HR API and expose Employees.Read

### Objective

Register the API as an OAuth 2.0 resource server in Entra ID and configure the Employee Portal to request delegated access to it.

### 17A.1 Create a feature branch

```bash
git checkout main
git pull origin main
git checkout -b hr-api-app
```

If the branch already exists locally, switch to it with `git checkout hr-api-app` rather than attempting to create it again.

### 17A.2 Add the random provider

Check `entra/versions.tf`. If the random provider is not already declared, add:

```hcl
random = {
  source  = "hashicorp/random"
  version = "~> 3.6"
}
```

### 17A.3 Extend entra/apps.tf

Preserve the existing Employee Portal resource and its Microsoft Graph `User.Read` permission. Add the HR API resources alongside it:

- `random_uuid.employees_read` — stable identifier for the delegated scope.
- `azuread_application.hr_api` — the PeaceLab HR API registration.
- `azuread_application_identifier_uri.hr_api` — the API identifier URI, `api://<hr-api-client-id>`.
- `azuread_service_principal.hr_api` — tenant service principal for the API.
- A second `required_resource_access` block on the Employee Portal requesting the HR API's `Employees.Read` scope.

The HR API application exposes a delegated permission with `value = "Employees.Read"` and `type = "User"`. Set `requested_access_token_version = 2` inside the application's `api { ... }` block. The original implementation corrected a provider schema error caused by placing this attribute at the top level.

The separate identifier-URI resource sets the URI after the application exists. The application resource uses `lifecycle { ignore_changes = [identifier_uris] }` to avoid competing management of that property.

Add this output to `entra/output.tf`:

```hcl
output "hr_api_client_id" {
  description = "Client ID of the PeaceLab HR API application"
  value       = azuread_application.hr_api.client_id
}
```

### 17A.4 Format, initialise and validate

```bash
terraform fmt -recursive
terraform -chdir=entra init -backend=false
terraform -chdir=entra validate
```

If validation reports that `requested_access_token_version` is unexpected, move it inside `api { ... }`. Do not delete the existing Employee Portal registration or its `User.Read` permission.

### 17A.5 Commit, review and apply

```bash
git add entra/versions.tf entra/apps.tf entra/output.tf
git commit -m "Step 17a: Register PeaceLab HR API (OAuth 2.0)"
git push -u origin hr-api-app
gh pr create --fill
gh pr checks --watch
```

After all checks pass:

```bash
gh pr merge --merge --delete-branch
git pull origin main
```

Open **Spacelift → peacelab-entra**, inspect the merge run and plan, select **Confirm**, and wait for **FINISHED**.

### 17A.6 Grant admin consent and retrieve group IDs

After the apply completes:

```bash
PORTAL_ID=$(az ad app list --display-name "PeaceLab Employee Portal" --query "[0].appId" -o tsv)
HR_API_ID=$(az ad app list --display-name "PeaceLab HR API" --query "[0].appId" -o tsv)

echo "Portal ID: $PORTAL_ID | HR API ID: $HR_API_ID"

az ad app permission admin-consent --id "$PORTAL_ID"
az ad app permission list-grants --id "$PORTAL_ID" -o table

az ad group show --group "SG-IT" --query id -o tsv
az ad group show --group "SG-HR" --query id -o tsv
```

Verify that both `User.Read` and `Employees.Read` are granted. Keep group IDs in local environment configuration, not in source code if they identify a real tenant.

### OAuth 2.0 roles

| Role | Project component | Responsibility |
|---|---|---|
| Client | PeaceLab Employee Portal | Requests an access token and calls the API |
| Authorisation server | Microsoft Entra ID | Authenticates the user, evaluates consent and issues tokens |
| Resource server | PeaceLab HR API | Validates the access token and authorises the request |

OIDC ID tokens tell the client who signed in. OAuth access tokens tell an API what the caller is allowed to do. The API must validate the audience (`aud`) and scope (`scp`), not merely accept any token from the tenant.

---

## Step 17B — Protect the HR API with OAuth 2.0 access tokens

### Objective

Build a local Flask resource server that accepts only valid Entra access tokens issued for the HR API, requires `Employees.Read`, and restricts access to the permitted security groups.

### 17B.1 Security decision

Authentication and authorisation are separate:

- **401 Unauthorized:** no bearer token, malformed token, invalid signature, wrong issuer, wrong audience or invalid/expired token.
- **403 Forbidden:** valid token, but missing the required `Employees.Read` scope or membership in an authorised group.

A valid ID token is not an API access token. The API must reject it because its audience is the client application, not the HR API.

### 17B.2 Install the API dependencies

From the repository root:

```bash
cd apps/hr-api
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

Use `.venv/bin/activate` on macOS/Linux. Keep `.venv/` out of Git.

### 17B.3 Configure the resource server

Set these environment variables locally:

| Variable | Meaning |
|---|---|
| `PEACELAB_TENANT_ID` | Entra tenant ID |
| `HR_API_CLIENT_ID` | HR API application/client ID (expected access-token audience) |
| `HR_ALLOWED_GROUP_IDS` | Comma-separated IDs of the permitted security groups |
| `PEACELAB_CLIENT_ID` | Employee Portal public client ID |
| `HR_API_URL` | Optional local API URL |

Example (replace placeholders with your own values):

```bash
export PEACELAB_TENANT_ID="<tenant-id>"
export HR_API_CLIENT_ID="<hr-api-client-id>"
export HR_ALLOWED_GROUP_IDS="<sg-it-object-id>,<sg-hr-object-id>"
export PEACELAB_CLIENT_ID="<employee-portal-client-id>"
export HR_API_URL="http://127.0.0.1:5001/employees"
```

### 17B.4 Run the Flask API

```bash
python api.py
```

The resource server loads the synthetic employee roster, resolves Entra signing keys through the tenant JWKS endpoint and validates incoming RS256 tokens. It checks issuer, audience and token lifetime, then requires `Employees.Read` and an allowed group claim.

### 17B.5 Acquire a token and call the API

Open a second terminal, activate the same virtual environment and configure the client environment variables. Run:

```bash
python call_api.py
```

The client uses MSAL interactive sign-in and requests the delegated scope:

```text
api://<hr-api-client-id>/Employees.Read
```

It sends the resulting access token in the HTTP header:

```http
Authorization: Bearer <access-token>
```

Do not print or publish the bearer token itself.

### 17B.6 Run the negative ID-token test

```bash
python call_api.py idtoken
```

This test deliberately sends an ID token to the API. It should fail audience validation and return an authentication error. This demonstrates why the API must distinguish an ID token from an access token.

### 17B.7 Verification matrix

| Test | Expected result | Reason |
|---|---|---|
| Valid access token, Employees.Read, allowed group | 200 | Authentication and authorisation pass |
| Missing bearer token | 401 | No caller credential |
| Invalid signature or malformed token | 401 | Token cannot be trusted |
| Wrong issuer or audience | 401 | Token was not issued for this API |
| Expired token | 401 | Token is outside its validity period |
| Valid token without Employees.Read | 403 | Required delegated permission is absent |
| Valid token without allowed group | 403 | User is not authorised for HR data |
| ID token sent instead of API access token | 401 | Audience is the client, not the API |

Record actual test output and environment details when running these cases. Do not mark an unexecuted test as passed.

## Troubleshooting notes

| Symptom | Likely cause | Resolution |
|---|---|---|
| Spacelift authentication `AADSTS7000215` | Secret ID used instead of secret Value, expired or mistyped secret | Create a new secret, copy its Value once and update the masked stack variable |
| Spacelift plan shows zero changes for a new hire | Employee added to YAML while Terraform reads CSV | Inspect the data source and update the effective CSV roster |
| Terraform unexpected attribute for `requested_access_token_version` | Attribute placed at application top level | Move it inside the `api { ... }` block |
| `gh pr checks --watch` initially reports no checks | GitHub checks have not attached yet | Wait briefly and rerun `gh pr checks --watch` |
| Existing feature branch error | Branch already exists locally | Use `git checkout <branch>` |
| Python cannot import `msal` in VS Code | Wrong Python interpreter selected | Select the project's `.venv` interpreter |
| API returns 401 | Token invalid or wrong audience/issuer | Check that the client requested the HR API scope and inspect claims without exposing the token |
| API returns 403 | Scope or group claim does not satisfy policy | Verify admin consent, `scp`, group membership and configured allowed group IDs |

## Evidence locations

Use the corresponding implementation screenshots beside the relevant chapter:

- Step 15: `docs/images/step15-*.png`
- Step 15B: `docs/images/step15b-*.png`
- Step 16: `docs/images/step16-*.png`
- Step 17A: `docs/images/step17a-*.png`
- Step 17B: `docs/images/step17b-*.png`

The screenshots should support the commands and outcomes described above. They are not substitutes for code or repeatable verification.
