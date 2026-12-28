# PeaceLab HR API

The demonstration is a Flask resource server protected by Microsoft Entra OAuth 2.0 access tokens. The API must validate token signature, issuer, audience and expiry, require Employees.Read, and enforce the documented group authorisation rule before returning employee data.

Do not trust an ID token at the API. Do not log bearer tokens or return real employee data. Implementation and tests will be added after reconciling the original source code and configuration.
