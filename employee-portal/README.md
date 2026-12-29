# PeaceLab Employee Portal

The Employee Portal demonstrates user sign-in with OpenID Connect using the authorisation-code flow with Proof Key for Code Exchange (PKCE).

After authentication, the client requests an OAuth 2.0 access token for the PeaceLab HR API with the delegated `Employees.Read` permission.

## Token handling

The ID token provides authentication information to the client application. It is not an API access token and must not be sent to the HR API as a substitute for one.

Use the appropriate public-client configuration for PKCE. Keep application secrets and tenant-specific configuration out of source control.
