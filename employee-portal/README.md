# PeaceLab Employee Portal — OIDC implementation runbook

The Employee Portal is the browser-facing client in the Phase 2 identity flow. It demonstrates interactive user authentication with Microsoft Entra ID using OpenID Connect (OIDC), the authorisation-code flow and Proof Key for Code Exchange (PKCE). It then requests a separate OAuth 2.0 access token for the PeaceLab HR API.

The sign-in example code is maintained under `apps/oidc-signin/` in the repository. This folder documents the application boundary and the repeatable setup.

## 1. Understand the token roles

Three concepts must remain separate:

- **ID token:** tells the OIDC client that the user authenticated. It contains identity claims for the client to consume.
- **Access token:** authorises a request to a particular API audience and contains delegated permission information.
- **Refresh token:** where issued and used, allows the client library to obtain new tokens under the provider's rules. Treat it as a credential.

The HR API must not accept an ID token as an API bearer token. The access token must be requested for the HR API's resource identifier and delegated `Employees.Read` scope.

## 2. Register the portal application through Terraform

The Employee Portal app registration is declared in the Entra Terraform root under `entra/apps.tf`. The Phase 2 implementation also configures the tenant service principal and exports the client ID used by the local sign-in program.

The automation service principal needs the documented `Application.ReadWrite.OwnedBy` Microsoft Graph application permission, with administrator consent, to create and manage applications it owns. Grant only the permission required by this implementation.

From the repository root:

```bash
cd entra
terraform fmt -recursive
terraform validate
terraform plan
```

Review the proposed application and service-principal resources. Apply through the approved Spacelift workflow rather than bypassing the remote approval process.

## 3. Configure enterprise application assignment and consent

After the application is created:

1. Open **Microsoft Entra admin centre → Enterprise applications**.
2. Find **PeaceLab Employee Portal**. Clear any search filter if it is not visible.
3. Open **Users and groups**.
4. Assign the intended group, recorded as **PeaceLab Synced Users**.
5. Open the app registration's **API permissions**.
6. Confirm delegated Microsoft Graph `User.Read` is present.
7. Grant administrator consent if required by the tenant's consent policy.
8. Confirm the permission status shows consent granted.

Group assignment limits who can use the enterprise application. Consent allows the client to request the delegated permission. They are separate controls and both must be checked.

## 4. Prepare the local Python sign-in client

Use the script in `apps/oidc-signin/` and install its dependencies in an isolated virtual environment. From the repository root:

```bash
python -m venv .venv
```

Activate the environment:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the dependencies listed by the sign-in application (or the project's requirements file):

```bash
python -m pip install --upgrade pip
python -m pip install -r apps/oidc-signin/requirements.txt
```

Configure the tenant ID, portal client ID, authority and redirect URI using the names expected by the script. Use placeholders in documentation and local environment variables for real values. Do not create a public-client secret: PKCE is designed for clients that cannot safely hold one.

Inspect the configuration before launch:

```bash
grep -Rni 'CLIENT_ID\|TENANT_ID\|AUTHORITY\|REDIRECT' apps/oidc-signin
```

## 5. Run the sign-in flow

Run the script using the repository's documented entry point:

```bash
python apps/oidc-signin/signin.py
```

The client creates a PKCE verifier and challenge, sends the browser to the Entra authorisation endpoint, receives the authorisation response at the configured redirect URI and exchanges the code using the verifier. MSAL handles protocol details and token caching according to the script configuration.

Expected behaviour:

1. A browser opens the Microsoft sign-in page.
2. An assigned test user authenticates.
3. The redirect returns control to the local client.
4. The client obtains an ID token and displays or inspects selected claims.
5. The client can request an API access token for the HR API scope after the resource application is registered.

If the browser returns a redirect mismatch, compare the exact scheme, host, port and path in the app registration with the URI configured by the local client. A localhost redirect with a different port is a different URI.

## 6. Inspect identity claims safely

The Phase 2 exercise inspects claims including:

| Claim | Meaning | Validation purpose |
|---|---|---|
| `iss` | Issuer | Confirms the expected identity authority |
| `aud` | Audience | Confirms the token was issued to the intended client |
| `oid` | Object ID | Stable tenant-local identifier for the user |
| `tid` | Tenant ID | Confirms the expected directory |
| `email` | Email-related identity claim, when emitted | Useful display/contact attribute, not a universal immutable identifier |
| `groups` | Group identifiers, when emitted | May support application-side role mapping, subject to token configuration |

Do not assume every optional claim is always present. Group overage can also change how group membership is represented. Never paste a complete live token into a public issue, README or screenshot.

## 7. Request the HR API access token

The portal requests a delegated access token for the API's `Employees.Read` scope after the Phase 2 API app registration is complete. Confirm the scope is exposed by the HR API app registration and consented as required.

The access token audience must identify the HR API. A Microsoft Graph token or an ID token is not interchangeable with an HR API access token. The API's resource server performs its own validation and authorisation.

## 8. Troubleshooting

| Symptom | Cause to check | Resolution |
|---|---|---|
| App not visible in Enterprise applications | Search filter or app registration not applied | Clear filter and verify the Terraform apply |
| User denied at sign-in | User/group not assigned or policy blocks sign-in | Verify group assignment and Conditional Access evaluation |
| Redirect URI error | URI mismatch | Match exact registered and local redirect URIs |
| Consent required | Delegated permission not consented | Review API permissions and grant consent through an authorised admin |
| No group claim | Optional claim not configured, user has many groups or token settings differ | Inspect token claims and use Microsoft Graph when group overage applies |
| API returns 401 | Wrong token type, issuer, audience or expiry | Request the API access token and inspect API validation configuration |
| API returns 403 | Scope or group authorisation missing | Confirm `Employees.Read` and authorised group membership |

## 9. Implementation references

- [Phase 2 complete walkthrough](../docs/implementation/phase-2.md)
- [Entra Terraform root](../entra/README.md)
- [HR API resource server](../hr-api/README.md)
- [API source code](../apps/hr-api/README.md)
