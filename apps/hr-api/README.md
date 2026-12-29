# PeaceLab HR API

A Flask resource server that protects `GET /employees` with Microsoft Entra ID OAuth 2.0 delegated access tokens.

## Request security

1. Requires a Bearer access token.
2. Retrieves signing keys from the configured Entra JWKS endpoint.
3. Validates the RS256 signature, issuer, audience and token lifetime.
4. Requires the delegated `Employees.Read` scope.
5. Checks membership in at least one configured authorised group.

Missing or invalid authentication returns **401**. An authenticated caller without the required scope or group authorisation receives **403**.

## Local configuration

Set the following environment variables locally. Do not commit their values:

- `PEACELAB_TENANT_ID`: Entra tenant ID.
- `HR_API_CLIENT_ID`: HR API application/client ID.
- `HR_ALLOWED_GROUP_IDS`: comma-separated IDs of authorised groups.
- `PEACELAB_CLIENT_ID`: Employee Portal public client ID.
- `HR_API_URL`: optional API URL; defaults to `http://127.0.0.1:5001/employees`.

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# Git Bash:
source .venv/Scripts/activate
pip install -r requirements.txt
python api.py
```

In a second terminal, configure the client environment variables and run:

```bash
python call_api.py
python call_api.py idtoken
```

The ID-token test should fail because an ID token is not intended for the API audience. The access-token test requires the delegated permission to be consented and the user to be in an authorised group.

## Data handling

Use synthetic test identities and data. Validate the configuration and test behaviour in a dedicated non-production tenant before deployment.
