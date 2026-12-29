# PeaceLab HR API — OAuth 2.0 resource-server runbook

The PeaceLab HR API is a demonstration resource server. It exposes employee data only to a caller presenting an Entra-issued OAuth 2.0 **access token** intended for this API. It does not accept an OIDC ID token as API authorisation.

The Phase 2 implementation separates application registration from API code: Terraform creates the Entra resource application and delegated permission; the Flask service validates incoming access tokens and applies scope and group authorisation.

## 1. Request security model

A request to the protected endpoint must pass each of these checks:

1. The HTTP request contains a Bearer token.
2. The token is signed by a trusted Entra signing key.
3. The signature algorithm and key are acceptable (the implementation expects RS256).
4. The issuer matches the configured tenant authority.
5. The audience identifies the HR API, not the portal or Microsoft Graph.
6. The token is within its validity period.
7. The delegated `Employees.Read` scope is present.
8. The caller belongs to an authorised group.

A valid signature alone does not grant access. Authentication establishes who the token represents; authorisation decides whether that identity may perform the requested operation.

## 2. Register the API in Entra

The resource application is defined in `entra/apps.tf` and outputs are maintained in `entra/output.tf`. The Phase 2 Terraform change creates:

- The PeaceLab HR API app registration.
- The Application ID URI used as the API resource identifier.
- A delegated `Employees.Read` scope.
- The tenant service principal.
- An output exposing the API client identifier for application configuration.

The recorded implementation used a Terraform-generated UUID for the scope identifier. Keep that value stable after deployment: changing a scope ID can break consent and client permission references.

Run the Entra checks:

```bash
cd entra
terraform fmt -recursive
terraform validate
terraform plan
```

Review the resource diff and deploy through the governed Spacelift run. In Entra, verify the app registration's Application ID URI and the enabled delegated scope. Grant admin consent where required.

## 3. Prepare the API runtime

The Flask API source is under `apps/hr-api/`. The directory contains the service implementation, dependency list and a client script used to exercise the protected endpoint.

From the repository root:

```bash
python -m venv .venv
```

Activate the virtual environment:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the API dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r apps/hr-api/requirements.txt
```

Configure the API using the environment variable names expected by `apps/hr-api/api.py`. At minimum, the service needs the tenant/authority context, API audience or client identifier, and authorised group configuration. Keep values in the local environment or secret manager, never in the repository.

Example shell pattern (replace placeholders; do not use literal values):

```bash
export TENANT_ID="<DIRECTORY_TENANT_ID>"
export API_CLIENT_ID="<HR_API_APPLICATION_ID>"
export AUTHORIZED_GROUP_IDS="<GROUP_OBJECT_ID>"
```

Check the actual source file for the precise variable names before launching:

```bash
grep -n 'os.environ\|getenv' apps/hr-api/api.py
```

## 4. Start the API

Run the Flask application from the repository root using the entry point in the source:

```bash
python apps/hr-api/api.py
```

Keep the server running in Terminal 1. The service should listen on its configured local address and expose the protected employee endpoint. Use the address printed by Flask; do not assume a different port if the source configuration has changed.

## 5. Exercise the endpoint

In Terminal 2, obtain an access token from the Employee Portal/MSAL sign-in flow for the API's delegated `Employees.Read` scope. Then call the endpoint using the client script or a direct HTTP request.

```bash
python apps/hr-api/call_api.py
```

The client script must send the access token as an HTTP Bearer token. Do not send an ID token. Do not commit the token or copy it into terminal transcripts that will be published.

A direct request has this general shape:

```bash
curl -i \
  -H "Authorization: Bearer <HR_API_ACCESS_TOKEN>" \
  http://127.0.0.1:<PORT>/employees
```

## 6. Expected security outcomes

| Test condition | Expected response class | Why |
|---|---|---|
| No Authorization header | 401 | No credential was presented |
| Malformed or invalid token | 401 | Token cannot be trusted |
| ID token presented to API | 401 | Wrong token type/audience |
| Expired token | 401 | Token is outside its validity window |
| Valid access token without `Employees.Read` | 403 | Authenticated caller lacks required delegated permission |
| Valid scope but caller not in authorised group | 403 | Caller fails application authorisation |
| Valid API token, scope and group | 200 | All authentication and authorisation checks pass |

The exact response body is defined by the API implementation. Use the status and server-side validation result to identify which control rejected the request.

## 7. Why JWKS validation matters

Entra publishes signing keys through its OpenID Connect metadata/JWKS endpoint. The API uses the token's key identifier to select the matching public key and verifies the signature. The service must also validate issuer, audience and token lifetime; decoding a JWT without cryptographic validation is not sufficient.

The JWKS endpoint can rotate keys. The implementation should use a key set/cache strategy that can refresh when a token references a new key. Do not pin a single signing key indefinitely.

## 8. Troubleshooting

| Symptom | Likely cause | What to inspect |
|---|---|---|
| 401 with no token | Client did not attach Authorization header | Inspect the HTTP request headers |
| 401 with ID token | Client sent the login token rather than API token | Request token for the HR API scope |
| 401 audience mismatch | API client ID / Application ID URI mismatch | Compare token `aud` with API configuration |
| 401 issuer mismatch | Wrong tenant authority | Compare `iss` with configured tenant issuer |
| 401 signature/key error | JWKS retrieval, key ID or algorithm mismatch | Inspect `kid`, metadata endpoint and network access |
| 403 missing scope | Client did not request or receive `Employees.Read` | Check scope string, consent and access-token claims |
| 403 group denied | Caller is not in configured authorised group | Verify group object ID and membership |
| Python import error | Dependencies installed outside active venv | Activate `.venv` and reinstall requirements |

## 9. Related implementation

- [Phase 2 guide](../docs/implementation/phase-2.md)
- [Entra app registration and permissions](../entra/README.md)
- [Employee Portal OIDC client](../employee-portal/README.md)
- [API source and local test commands](../apps/hr-api/README.md)
