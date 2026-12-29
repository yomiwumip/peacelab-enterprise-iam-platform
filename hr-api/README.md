# PeaceLab HR API

The HR API is a demonstration resource server protected by Microsoft Entra OAuth 2.0 access tokens.

The API validates the token signature, issuer, audience and expiry, requires the delegated `Employees.Read` scope, and applies group-based authorisation before returning protected employee resources.

An ID token is not accepted as an API access token. Authentication and authorisation are separate checks: a valid token does not automatically grant access to the requested resource.

Use synthetic employee data only. Do not log bearer tokens or expose unnecessary personal information.
