import os
from pathlib import Path
from typing import Any

import jwt
import yaml
from flask import Flask, jsonify, request
from jwt import PyJWKClient

app = Flask(__name__)

TENANT_ID = os.environ.get("PEACELAB_TENANT_ID")
HR_API_CLIENT_ID = os.environ.get("HR_API_CLIENT_ID")
ALLOWED_GROUP_IDS = {
    gid.strip()
    for gid in os.environ.get("HR_ALLOWED_GROUP_IDS", "").split(",")
    if gid.strip()
}

if not TENANT_ID or not HR_API_CLIENT_ID or not ALLOWED_GROUP_IDS:
    raise RuntimeError(
        "Set PEACELAB_TENANT_ID, HR_API_CLIENT_ID, and HR_ALLOWED_GROUP_IDS before starting api.py."
    )

ISSUER = f"https://login.microsoftonline.com/{TENANT_ID}/v2.0"
JWKS_URI = f"https://login.microsoftonline.com/{TENANT_ID}/discovery/v2.0/keys"
jwks_client = PyJWKClient(JWKS_URI)


def load_employees() -> list[dict[str, Any]]:
    repo_root = Path(__file__).resolve().parents[2]
    candidates = [
        repo_root / "entra" / "users.yaml",
        repo_root / "users.yaml",
    ]
    for path in candidates:
        if path.exists():
            with path.open("r", encoding="utf-8") as fh:
                data = yaml.safe_load(fh) or {}
            if isinstance(data, list):
                return data
            if isinstance(data, dict):
                for key in ("users", "employees"):
                    if isinstance(data.get(key), list):
                        return data[key]
                return [data]
    return []


def authenticate_and_authorize(
    auth_header: str | None,
) -> tuple[dict[str, Any] | None, int, str]:
    if not auth_header or not auth_header.startswith("Bearer "):
        return None, 401, "Missing or malformed Authorization Bearer token"

    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        return None, 401, "Empty Bearer token"

    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            audience=HR_API_CLIENT_ID,
            issuer=ISSUER,
            options={"require": ["exp", "nbf", "iat", "aud", "iss"]},
        )
    except jwt.ExpiredSignatureError:
        return None, 401, "Token has expired"
    except jwt.InvalidAudienceError:
        return None, 401, "Token audience (aud) does not match HR API client ID"
    except jwt.InvalidIssuerError:
        return None, 401, "Token issuer (iss) does not match expected Entra tenant"
    except jwt.PyJWTError as exc:
        return None, 401, f"Invalid token: {exc}"

    scopes = set(str(claims.get("scp", "")).split())
    if "Employees.Read" not in scopes:
        return None, 403, "Missing required scope: Employees.Read"

    user_groups = set(claims.get("groups", []) or [])
    if not (user_groups & ALLOWED_GROUP_IDS):
        return None, 403, "User is not a member of an allowed group (SG-IT or SG-HR)"

    return claims, 200, "Authorized"


@app.get("/employees")
def get_employees():
    claims, status_code, message = authenticate_and_authorize(
        request.headers.get("Authorization")
    )
    if status_code != 200:
        return jsonify({"error": message}), status_code

    employees = load_employees()
    return jsonify(
        {
            "caller": {
                "upn": claims.get("preferred_username"),
                "oid": claims.get("oid"),
                "scopes": str(claims.get("scp", "")).split(),
                "groups": claims.get("groups", []),
            },
            "count": len(employees),
            "employees": employees,
        }
    ), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
