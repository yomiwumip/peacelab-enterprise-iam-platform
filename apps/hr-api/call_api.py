import json
import os
import sys

import msal
import requests

CLIENT_ID = os.environ.get("PEACELAB_CLIENT_ID")
TENANT_ID = os.environ.get("PEACELAB_TENANT_ID")
HR_API_CLIENT_ID = os.environ.get("HR_API_CLIENT_ID")
API_URL = os.environ.get("HR_API_URL", "http://127.0.0.1:5001/employees")

if not CLIENT_ID or not TENANT_ID or not HR_API_CLIENT_ID:
    print("Error: Set PEACELAB_CLIENT_ID, PEACELAB_TENANT_ID, and HR_API_CLIENT_ID first.")
    sys.exit(1)

mode = sys.argv[1].lower() if len(sys.argv) > 1 else "access"
authority = f"https://login.microsoftonline.com/{TENANT_ID}"
scope = f"api://{HR_API_CLIENT_ID}/Employees.Read"

app = msal.PublicClientApplication(client_id=CLIENT_ID, authority=authority)
result = app.acquire_token_interactive(scopes=[scope])

if mode == "idtoken":
    id_token = result.get("id_token")
    if not id_token:
        print("Failed to acquire ID token:", result.get("error"), result.get("error_description"))
        sys.exit(1)
    print("\n--- Calling /employees with ID TOKEN (expecting 401 due to wrong aud) ---")
    resp = requests.get(
        API_URL,
        headers={"Authorization": f"Bearer {id_token}"},
        timeout=15,
    )
    print("HTTP Status:", resp.status_code)
    print(json.dumps(resp.json(), indent=2))
    sys.exit(0)

access_token = result.get("access_token")
if not access_token:
    print("Failed to acquire access token:", result.get("error"), result.get("error_description"))
    sys.exit(1)

print(f"\n--- Calling {API_URL} with ACCESS TOKEN for scope {scope} ---")
resp = requests.get(
    API_URL,
    headers={"Authorization": f"Bearer {access_token}"},
    timeout=15,
)
print("HTTP Status:", resp.status_code)
try:
    print(json.dumps(resp.json(), indent=2))
except ValueError:
    print(resp.text)
