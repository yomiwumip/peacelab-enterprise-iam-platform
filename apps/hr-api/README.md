# PeaceLab HR API

This Flask resource server protects `GET /employees` with Microsoft Entra ID OAuth 2.0 delegated access tokens.

## Security checks

1. Requires a Bearer token.
2. Resolves the signing key from the tenant's Entra JWKS endpoint.
3. Validates RS256 signature, issuer, audience, expiry, not-before and required time claims.
4. Requires the delegated `Employees.Read` scope.
5. Requires membership in at least one configured allowed group.

Authentication failures return **401**. Authenticated callers missing the required scope or group membership receive **403**.

## Configuration

Set these environment variables locally; never commit their values:

- `PEACELAB_TENANT_ID`: Entra tenant ID.
- `HR_API_CLIENT_ID`: application/client ID of the HR API.
- `HR_ALLOWED_GROUP_IDS`: comma-separated object IDs for permitted groups.
- `PEACELAB_CLIENT_ID`: public client ID of the employee portal app (client script only).
- `HR_API_URL`: optional API URL; defaults to `http://127.0.0.1:5001/employees`.

## Local run

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
python api.py
```

In a second terminal, configure the client variables and run:

```bash
python call_api.py
python call_api.py idtoken
```

The ID-token test is expected to fail audience validation because an ID token is not an API access token. The access-token test requires a consented `Employees.Read` permission and a user in an allowed group.

## Data handling

The loader reads the synthetic roster from `entra/users.yaml` or `users.yaml`. Do not place real employee data in this public repository. This source reflects the implementation record; validate configuration and tests in a dedicated non-production tenant before deployment.
