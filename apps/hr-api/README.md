# HR API source — local development and security tests

This folder contains the runnable Flask resource server and the client used to call it. The API is protected by Microsoft Entra OAuth 2.0 access tokens. The endpoint is deliberately protected by multiple checks: token validation, delegated scope enforcement and group-based authorisation.

## Files

| File | Responsibility |
|---|---|
| `api.py` | Flask app, bearer-token extraction, JWKS-backed JWT validation and authorisation |
| `call_api.py` | Client-side request exercise against the protected endpoint |
| `requirements.txt` | Python dependencies needed to run the service and client |

## 1. Create an isolated Python environment

Run from the repository root:

```bash
python -m venv .venv
```

Activate it:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r apps/hr-api/requirements.txt
python -m pip freeze
```

The virtual environment is local runtime state and must not be committed.

## 2. Configure the resource server

Inspect the configuration reads before exporting environment values:

```bash
grep -nE 'os\.environ|getenv|JWKS|ISSUER|AUDIENCE|SCOPE|GROUP' apps/hr-api/api.py
```

Set the tenant authority, API audience/client ID and authorised group identifier using the exact variable names in the source. The following is a pattern, not a substitute for checking the code:

```bash
export TENANT_ID="<DIRECTORY_TENANT_ID>"
export API_CLIENT_ID="<HR_API_APPLICATION_ID>"
export AUTHORIZED_GROUP_IDS="<GROUP_OBJECT_ID>"
```

Never put a live bearer token, client secret or private key into this file. The API should not need a client secret to validate an Entra-signed access token; it retrieves public signing keys from the issuer's JWKS endpoint.

## 3. Start the server

Terminal 1:

```bash
python apps/hr-api/api.py
```

Wait for the Flask startup message. Keep this terminal open. If the service fails during startup, read the exception before attempting a client call; a missing environment variable or dependency should be corrected first.

## 4. Call the API

Terminal 2, with the same virtual environment active:

```bash
python apps/hr-api/call_api.py
```

The client must obtain or receive an access token for the API's `Employees.Read` delegated scope and send:

```http
Authorization: Bearer <HR_API_ACCESS_TOKEN>
```

The ID token from the portal's sign-in response is not a valid substitute. The API's audience check should reject it.

## 5. Understand the validation sequence

The request pipeline should be read in this order:

1. Extract the Bearer token from the Authorization header.
2. Reject a missing or malformed token.
3. Obtain the issuer's JSON Web Key Set (JWKS).
4. Select the signing key identified by the JWT `kid`.
5. Verify the RS256 signature.
6. Validate issuer and audience.
7. Validate `exp` and applicable time claims.
8. Read the delegated scope claim and require `Employees.Read`.
9. Check membership against the configured authorised group.
10. Return the protected employee response only when all checks pass.

Do not remove issuer or audience checks to make a local test pass. Fix the tenant, resource identifier or token request instead.

## 6. Five negative and positive test cases

Use the tests described in the Phase 2 implementation record. At minimum, cover:

| Case | Input | Expected outcome |
|---|---|---|
| Missing token | No Authorization header | 401 Unauthorized |
| Invalid token | Malformed, expired or incorrectly signed token | 401 Unauthorized |
| Wrong token type/audience | ID token or token for another resource | 401 Unauthorized |
| Insufficient permission | Valid API token without `Employees.Read` | 403 Forbidden |
| Valid authorised caller | Valid API access token, scope and allowed group | 200 OK |

A further group-negative test is valuable: a valid token with the required scope but without authorised group membership should receive 403.

## 7. Troubleshooting

- **Connection refused:** verify that Terminal 1 is still running and that the client uses the same host and port.
- **Missing configuration:** compare environment variable names in `api.py` with the shell exports.
- **JWKS retrieval failure:** verify the configured issuer and outbound connectivity to the Entra metadata endpoint.
- **Audience mismatch:** compare the API's configured audience with the access token's `aud` claim.
- **Scope failure:** confirm the client requested the API's delegated `Employees.Read` scope and consent is granted.
- **Group failure:** compare the configured group object ID with the caller's actual membership. Do not use a display name where the code expects an object ID.

## 8. Stop and clean up

Stop the Flask server with Ctrl+C. Deactivate the virtual environment:

```bash
deactivate
```

Check the working tree before committing:

```bash
git status --short
```

Do not commit `.venv/`, local environment files, tokens, private keys or generated state.

## Related guides

- [HR API architecture and registration](../../hr-api/README.md)
- [Employee Portal](../../employee-portal/README.md)
- [Phase 2 implementation](../../docs/implementation/phase-2.md)
