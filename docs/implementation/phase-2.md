# Phase 2 — GitOps delivery, OIDC sign-in and protected HR API

**Phase 2 extends the PeaceLab identity platform from directory provisioning into a complete, governed employee access journey.** It moves Terraform execution into Spacelift, proves the joiner workflow through a reviewed change, implements employee sign-in using OIDC authorisation code with PKCE, and protects an HR API with OAuth 2.0 access-token validation.

## Phase 2 at a glance

| Stage | Engineering outcome |
|---|---|
| Step 15 | Entra Terraform stack managed by Spacelift with remote state, masked credentials and manual approval |
| Step 15B | Synthetic employee hire proposed through Git, reviewed through a pull request and processed by separate provider stacks |
| Step 16 | Employee Portal application registration and OIDC sign-in using MSAL with PKCE |
| Step 17A | HR API resource application registration and `Employees.Read` scope |
| Step 17B | Flask resource server validates Entra access tokens and enforces group-based authorisation |

Each stage below retains the implementation sequence and provides the objective, configuration actions, rationale, commands and verification evidence needed to reproduce the build.

---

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


---

# Detailed execution notes from the Phase 2 lab

The sections below preserve the operational sequence and the reasoning behind the implementation. They complement the overview above and give a clone-and-run path without exposing the original tenant's identifiers, employee sign-in names or credentials.

## Step 15 — Create the Entra Spacelift stack

### 15.1 Stack details

In Spacelift, create a new stack with these settings:

| Setting | Value |
|---|---|
| Stack name | `peacelab-entra` |
| Space | `root` |
| Label | `github-comment` |
| Description | Microsoft Entra ID GitOps stack for PeaceLab |

The label enables the GitHub pull-request plan-comment integration. Keep the stack name distinct from the existing Okta stack so that the two provider roots have separate state and deployment controls.

### 15.2 Connect the source repository

Select GitHub as the VCS provider and configure:

| Setting | Value |
|---|---|
| Repository | `PeaceLabportal/IAM-Terraform` |
| Branch | `main` |
| Project root | `entra` |
| Additional project glob 1 | `entra/users.yaml` |
| Additional project glob 2 | `entra/users.csv` |
| Sparse checkout paths | Leave blank unless the repository layout requires it |

The project root scopes Terraform execution to the Entra directory. The additional globs are important because roster edits must trigger the stack even when the changed file is outside the Terraform HCL files.

### 15.3 Select the vendor and Terraform version

Choose the Azure / Microsoft Entra provider workflow used by the stack and pin Terraform to **1.5.7**, matching the recorded implementation. Keep the same version locally to reduce differences between local validation and remote planning.

### 15.4 Configure execution behaviour

Set the stack to use remote state and leave automatic deployment disabled. The recorded configuration uses:

- Autodeploy: Off.
- Secret masking: On.
- Stack deletion protection: On.
- Manual confirmation before apply.

The purpose of disabling autodeploy is to make a successful plan pause for a human decision. The plan must be inspected for unexpected user replacement, group removal, app registration changes or destructive operations before confirmation.

### 15.5 Import existing Terraform state

The Entra configuration already manages resources created during Phase 1. The new stack must adopt the existing state rather than treating every resource as new.

Use the Spacelift state import workflow to import the existing Entra `terraform.tfstate` into the new stack. Confirm the state belongs to the Entra root and not the Okta root. After import, trigger a plan and compare it with the expected current tenant state. A clean adoption plan should not propose recreating every existing object.

Do not upload state to a public repository or paste it into chat. State can contain sensitive attributes even when provider secrets are masked.

### 15.6 Configure stack environment variables

Create the following environment variables in the stack's **Environment** area:

| Variable | Purpose | Secret setting |
|---|---|---|
| `ARM_CLIENT_ID` | Entra automation application/client ID | Non-secret |
| `ARM_CLIENT_SECRET` | Entra automation client secret value | Secret |
| `ARM_TENANT_ID` | Directory tenant ID | Non-secret |
| `TF_VAR_domain_name` | Tenant domain used by Terraform | Non-secret |
| `TF_VAR_tenant_id` | Tenant ID consumed by Terraform variables | Non-secret |

Use your own tenant values. Mark the client secret as secret so it is masked in run output. The original lab encountered `AADSTS7000215` because the secret **ID** was copied instead of the secret **Value**. Entra displays the value only when the secret is first created. If it is no longer available, create a replacement, copy its Value immediately, update the Spacelift secret and rerun the stack.

### 15.7 Authenticate Azure CLI locally

For an Entra-only tenant context without an Azure subscription, use:

```bash
az login --allow-no-subscriptions
az account show --query tenantId -o tsv
```

This confirms the CLI session is associated with the intended directory. It does not replace the Spacelift service-principal credentials used by the remote stack.

### 15.8 Validate the first tracked run

Push or merge a harmless reviewed change and inspect the tracked run. Confirm that:

- The run selects the Entra project root.
- Terraform initialises with the expected version.
- Provider authentication succeeds.
- The plan contains the expected resource changes.
- The run pauses at the unconfirmed state because Autodeploy is off.

Only confirm after reviewing the resource list and plan output.

## Step 15B — Demonstrate an end-to-end employee hire

This lab demonstrates the complete GitOps path for a synthetic new employee, Jordan Lee.

### 15B.1 Inspect the actual data source

From the repository root:

```bash
git checkout main
git pull
sed -n '1,80p' entra/users.csv
sed -n '1,80p' entra/users.yaml
```

Check which file the Terraform resources actually decode. In the recorded implementation, the user resources are driven by `entra/users.csv`. The YAML roster is also present and is used by parts of the application/API demonstration, but a YAML-only edit does not create a Terraform user if the Terraform expression is reading CSV. This was a real implementation correction, not a theoretical warning.

### 15B.2 Create a feature branch and add the hire

```bash
git checkout -b hire-jordan-lee
```

Add the synthetic employee to the CSV using the existing column names and formatting. Keep the corresponding YAML data consistent with the project schema. Do not add real employee data to this public example.

Before committing, inspect the diff:

```bash
git diff --check
git diff -- entra/users.csv entra/users.yaml
```

Confirm the new row is valid and no existing employee's attributes have been unintentionally changed.

### 15B.3 Commit, push and open the pull request

```bash
git add entra/users.csv entra/users.yaml
git commit -m "Add synthetic employee Jordan Lee"
git push -u origin hire-jordan-lee
gh pr create --fill
gh pr checks --watch
```

The pull request is the review boundary. Check that the change is limited to the intended employee record and that the CI checks complete successfully. Review the Entra and Okta plan comments separately.

### 15B.4 Merge and approve provider runs

After review:

```bash
gh pr merge --merge --delete-branch
git checkout main
git pull
```

Open the tracked Entra and Okta runs in Spacelift. Review each plan and confirm each stack independently. Do not assume that the Entra apply automatically provisions the Okta identity.

### 15B.5 Verify the result in both identity providers

In Entra admin centre, locate the synthetic user and verify the expected group memberships, including the relevant synced and role-based groups. In Okta Admin Console, locate the corresponding user and verify profile and group membership.

If the user exists in one provider but not the other, treat this as partial completion. Inspect the failed stack's plan and run log, correct the cause and complete the missing provider deployment.

## Step 16 — Register and test the Employee Portal OIDC client

### 16.1 Grant the Terraform automation principal application-registration permission

The Terraform service principal needs the Microsoft Graph application permission `Application.ReadWrite.OwnedBy` to create and manage application registrations it owns. This is narrower than granting a broad directory-wide application administrator role.

The Graph application ID is a public Microsoft identifier; the permission identifier used in the recorded lab is:

```bash
APP_ID=$(az ad app list --display-name "sp-terraform-PeaceLab-entra" --query "[0].appId" -o tsv)
echo "Terraform App ID: $APP_ID"
az ad app permission add --id "$APP_ID" --api 00000003-0000-0000-c000-000000000000 --api-permissions 18a4783c-866b-4cc7-a460-3d5e5662c884=Role
az ad app permission admin-consent --id "$APP_ID"
az ad app permission list --id "$APP_ID" -o table
```

The final command is a verification step. Confirm that the permission is present and consented before asking Terraform to create the portal app. The command requires an appropriately privileged administrator session.

### 16.2 Add the portal app registration in Terraform

Create a feature branch from the latest main:

```bash
git checkout main
git pull
git checkout -b oidc-portal-app
```

Add the Employee Portal app registration and service principal to `entra/apps.tf`, following the resource structure already used in the repository. The important design settings are:

- A public OIDC client suitable for interactive sign-in.
- A localhost redirect URI for the local demonstration.
- No client secret in the Python client.
- App-role assignment required on the enterprise application.
- Optional identity claims only where supported and needed.
- A Terraform output for the portal client ID.

Format and validate before opening the PR:

```bash
cd entra
terraform fmt -recursive
terraform validate
terraform plan
cd ..
git diff --check
git diff
```

Commit and deploy through the normal PR and Spacelift workflow. Verify the app registration and service principal exist before moving to user assignment.

### 16.3 Assign the synced employee group

In Entra admin centre:

1. Open **Enterprise applications → All applications**.
2. Search for **PeaceLab Employee Portal**. If it is not visible, clear any active filter such as an empty Application ID filter.
3. Open **Users and groups**.
4. Select **Add user/group**.
5. Choose **PeaceLab Synced Users**.
6. Select and assign the group.
7. Confirm the group appears in the assignment list.

Because the service principal requires assignment, a user outside the assigned group should not be able to sign in to the enterprise application.

### 16.4 Grant delegated User.Read consent

The portal's sign-in example requests delegated Microsoft Graph `User.Read`. In a tenant where users cannot consent to applications, an administrator must grant consent once.

Use the app registration's **API permissions → Grant admin consent** action. Verify the permission shows as granted. Consent and enterprise application assignment are separate checks: consent authorises the requested delegated permission, while assignment controls who may access the enterprise app.

### 16.5 Create the local Python client

The repository now includes:

- `apps/oidc-signin/signin.py`
- `apps/oidc-signin/requirements.txt`

From the repository root:

```bash
python -m venv .venv
```

Activate the environment:

```bash
# Git Bash on Windows
source .venv/Scripts/activate

# macOS / Linux
source .venv/bin/activate
```

Install the dependency:

```bash
python -m pip install --upgrade pip
python -m pip install -r apps/oidc-signin/requirements.txt
```

Set the two runtime values in the terminal. Do not hard-code them into Python:

```bash
export PEACELAB_CLIENT_ID="<EMPLOYEE_PORTAL_CLIENT_ID>"
export PEACELAB_TENANT_ID="<DIRECTORY_TENANT_ID>"
python apps/oidc-signin/signin.py
```

MSAL creates the PKCE verifier/challenge, starts the localhost redirect listener, opens the browser and redeems the authorisation code. The script prints the returned ID-token claims as JSON. Sign in using an enabled synthetic user assigned to **PeaceLab Synced Users**.

### 16.6 Interpret the claims

- `iss`: the issuer that created the token.
- `aud`: the application client ID for which the ID token was issued.
- `oid`: the user's tenant-local object identifier.
- `tid`: the directory tenant identifier.
- `preferred_username`: sign-in name, where emitted.
- `email`: optional and not guaranteed; it may be absent if the user's mail attribute or requested scopes/claims do not provide it.
- `groups`: group object identifiers where group claims are configured and fit in the token.

The script decodes and displays claims for learning. Do not use unvalidated decoded claims as an API authorisation decision, and do not publish a live token or a screenshot containing personal identifiers.

### 16.7 Commit the sign-in client

Ensure `.venv/` is ignored, then commit the client through a PR:

```bash
grep -qxF '.venv/' .gitignore || echo '.venv/' >> .gitignore
git checkout -b oidc-signin-script
git add .gitignore apps/oidc-signin/signin.py apps/oidc-signin/requirements.txt
git commit -m "Add Python OIDC PKCE sign-in client"
git push -u origin oidc-signin-script
gh pr create --fill
gh pr checks --watch
```

After checks pass:

```bash
gh pr merge --merge --delete-branch
git checkout main
git pull
```

## Step 17A — Register the PeaceLab HR API resource application

The portal and the API are separate application identities. The portal is the client; the HR API is the resource server. The API registration exposes a delegated permission named `Employees.Read`.

### 17A.1 Create a feature branch

```bash
git checkout main
git pull
git checkout -b hr-api-app
```

### 17A.2 Update the Entra Terraform app resources

Add the HR API app registration, Application ID URI, delegated scope and service principal in `entra/apps.tf`. Use a generated UUID for the scope identifier and preserve it after deployment. The scope's human-readable value is `Employees.Read`.

Add an output for the HR API client ID in `entra/output.tf`. The client ID is used by the API and by the portal client when requesting the resource scope. Do not publish your real tenant's app IDs in this public repository; use placeholders in documentation.

### 17A.3 Format, validate and review

```bash
cd entra
terraform fmt -recursive
terraform validate
terraform plan
cd ..
git diff --check
git diff -- entra/apps.tf entra/output.tf
```

The recorded lab corrected a schema placement error during this step. Keep the scope declaration inside the application resource's supported schema and rerun both `terraform fmt` and `terraform validate` after moving it. Do not rely on a visually plausible HCL block; provider schema validation is the check.

### 17A.4 Deploy and grant portal consent

Commit the Terraform change and deploy through the pull-request and Spacelift workflow. After the API app registration exists:

1. Open **App registrations → PeaceLab HR API**.
2. Confirm its Application ID URI.
3. Open **Expose an API** and confirm the enabled `Employees.Read` delegated scope.
4. Open **PeaceLab Employee Portal → API permissions**.
5. Add the HR API delegated permission if it is not already present.
6. Grant administrator consent where required.
7. Confirm the portal's permission grant is visible.

Useful verification commands:

```bash
PORTAL_ID=$(az ad app list --display-name "PeaceLab Employee Portal" --query "[0].appId" -o tsv)
HR_API_ID=$(az ad app list --display-name "PeaceLab HR API" --query "[0].appId" -o tsv)
TENANT_ID=$(az account show --query tenantId -o tsv)
printf 'Tenant: %s\nPortal: %s\nHR API: %s\n' "$TENANT_ID" "$PORTAL_ID" "$HR_API_ID"
az ad app permission list-grants --id "$PORTAL_ID" -o table
```

These commands query your current tenant and avoid copying tenant-specific identifiers into source files.

## Step 17B — Build and test the protected HR API

### 17B.1 Create the runtime environment

```bash
git checkout main
git pull
git checkout -b hr-api-code
mkdir -p apps/hr-api
python -m venv .venv
source .venv/Scripts/activate
python -m pip install flask "PyJWT[crypto]" pyyaml requests msal
```

On macOS/Linux, activate with `source .venv/bin/activate`. The project requirements are recorded in `apps/hr-api/requirements.txt`.

### 17B.2 Configure the API

The API reads the tenant ID, API client ID and allowed group object IDs from the process environment. Use the exact variable names in the committed source:

```bash
export PEACELAB_TENANT_ID="<DIRECTORY_TENANT_ID>"
export HR_API_CLIENT_ID="<HR_API_APPLICATION_ID>"
export HR_ALLOWED_GROUP_IDS="<SG_IT_OBJECT_ID>,<SG_HR_OBJECT_ID>"
```

The API uses group object IDs rather than display names because Entra group claims contain immutable identifiers. Retrieve your own group IDs:

```bash
az ad group show --group "SG-IT" --query "{displayName:displayName,id:id}" -o table
az ad group show --group "SG-HR" --query "{displayName:displayName,id:id}" -o table
```

The service loads the synthetic employee roster from the repository YAML file. It should not be pointed at a real HR production export for this demonstration.

### 17B.3 Start the Flask resource server

Terminal 1:

```bash
python apps/hr-api/api.py
```

The recorded implementation listens on port 5001 and protects `GET /employees`. Keep this process running while executing the tests from a second terminal.

### 17B.4 Configure the client

Terminal 2, activate the same virtual environment and set:

```bash
export PEACELAB_CLIENT_ID="<EMPLOYEE_PORTAL_CLIENT_ID>"
export PEACELAB_TENANT_ID="<DIRECTORY_TENANT_ID>"
export HR_API_CLIENT_ID="<HR_API_APPLICATION_ID>"
export HR_API_URL="http://127.0.0.1:5001/employees"
```

The client requests the delegated scope:

```text
api://<HR_API_APPLICATION_ID>/Employees.Read
```

It uses MSAL to authenticate the user and Requests to call the API with the returned access token.

### 17B.5 Run the five security tests

**Test 1 — no token (expect 401):**

```bash
curl -i http://127.0.0.1:5001/employees
```

This confirms the endpoint rejects a request without an Authorization header.

**Test 2 — fake token (expect 401):**

```bash
curl -i -H "Authorization: Bearer not-a-real-token" http://127.0.0.1:5001/employees
```

This confirms a malformed token cannot pass JWT signature validation.

**Test 3 — ID token instead of API access token (expect 401):**

```bash
python apps/hr-api/call_api.py idtoken
```

The ID token's audience is the Employee Portal client, not the HR API. The API must reject it even though it was issued by Entra and cryptographically signed.

**Test 4 — allowed user with API access token (expect 200):**

```bash
python apps/hr-api/call_api.py
```

Sign in as a synthetic user assigned to the portal and belonging to one of the allowed groups (for example, SG-IT or SG-HR). The request should pass signature, issuer, audience, expiry, scope and group checks.

**Test 5 — valid token but user outside allowed groups (expect 403):**

Run the client as an assigned synthetic user who does not belong to SG-IT or SG-HR. The token can be valid and contain `Employees.Read`, but the API should still deny access because group authorisation fails.

### 17B.6 Interpret the five results

| Test | Expected | Control proved |
|---|---:|---|
| No bearer token | 401 | Token presence |
| Fake token | 401 | Signature/format validation |
| ID token | 401 | Audience separation |
| Allowed API access token | 200 | Full authentication and authorisation |
| Valid token, disallowed group | 403 | Group-based authorisation |

A 401 means the request did not establish valid API authentication. A 403 means the caller authenticated but did not satisfy the API's authorisation requirements. Do not change the API to return 200 simply to make the demonstration pass; investigate the token audience, scope and group claims.

### 17B.7 Commit the API implementation

After testing:

```bash
deactivate
git status --short
git add apps/hr-api
git commit -m "Protect HR API with OAuth 2.0 access tokens"
git push -u origin hr-api-code
gh pr create --fill
gh pr checks --watch
```

After the checks pass and the change is reviewed:

```bash
gh pr merge --merge --delete-branch
git checkout main
git pull
```

## Phase 2 troubleshooting reference

| Error / symptom | Root cause to investigate | Corrective action |
|---|---|---|
| Spacelift Entra run reports `AADSTS7000215` | Client secret ID used instead of secret value | Rotate the secret, copy its Value and update the masked stack variable |
| Stack does not trigger on roster edit | Roster path not included in project globs | Confirm both CSV and YAML globs are configured |
| Hire absent from plan | Terraform reads CSV while only YAML was edited | Update the actual CSV source and keep YAML aligned |
| App registration permission denied | Automation principal lacks `Application.ReadWrite.OwnedBy` or consent | Add the required permission and obtain admin consent |
| Employee Portal hidden in Enterprise applications | Active search filter is excluding it | Clear the filter and search again |
| Portal sign-in denied | Group assignment or policy requirement not met | Check enterprise app assignment and sign-in logs |
| OIDC redirect URI mismatch | Registered and local redirect URIs differ | Match exact localhost URI and scheme |
| Email claim absent | Optional claim not populated for the user/token request | Treat email as optional; use stable object ID for identity |
| API 401 | Wrong token type, issuer, audience, expiry or signature | Inspect the access token intended for the HR API and API configuration |
| API 403 | Missing delegated scope or group membership | Verify `Employees.Read` consent and the user's group object IDs |

