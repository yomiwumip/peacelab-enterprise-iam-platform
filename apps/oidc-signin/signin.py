"""Interactive OIDC sign-in demonstration for the PeaceLab Employee Portal.

Configure PEACELAB_CLIENT_ID and PEACELAB_TENANT_ID in the shell before
running. This is a public-client example and intentionally has no client secret.
"""

import json
import os
import sys

import msal

client_id = os.environ.get("PEACELAB_CLIENT_ID")
tenant_id = os.environ.get("PEACELAB_TENANT_ID")

if not client_id or not tenant_id:
    print("Error: Set PEACELAB_CLIENT_ID and PEACELAB_TENANT_ID first.")
    sys.exit(1)

authority = f"https://login.microsoftonline.com/{tenant_id}"
app = msal.PublicClientApplication(client_id=client_id, authority=authority)

# MSAL performs the interactive authorisation-code flow with PKCE and uses
# a temporary localhost redirect listener. No client secret is stored here.
result = app.acquire_token_interactive(scopes=["User.Read"])

if "id_token_claims" not in result:
    print("Sign-in failed:", result.get("error"), result.get("error_description"))
    sys.exit(1)

print("\n=== Sign-In Successful! Decoded ID Token Claims ===")
print(json.dumps(result["id_token_claims"], indent=2))
