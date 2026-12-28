# Architecture

The platform has two independently managed identity-provider domains (Microsoft Entra ID and Okta) consuming a common HR-style roster. GitHub pull requests provide change control; GitHub Actions performs static validation; Spacelift provides remote state, speculative plans and a human approval boundary before apply.

The Employee Portal uses OpenID Connect authorisation code with PKCE. It then requests an OAuth 2.0 access token for the PeaceLab HR API using delegated Employees.Read. An ID token is for the client application; it must not be accepted as an API access token.

The rendered data-flow image is intended at iam-architecture-data-flow.png. The root README contains a text fallback.
