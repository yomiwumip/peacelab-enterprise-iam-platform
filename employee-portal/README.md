# PeaceLab Employee Portal

The portal demonstrates OpenID Connect sign-in using the authorisation-code flow with PKCE. The recorded walkthrough uses Python to launch sign-in and inspect an ID token. The next stage requests an OAuth 2.0 access token for the HR API using Employees.Read.

An ID token establishes authentication context for the client. It is not an API access token. Keep client configuration and secrets out of source control; prefer a public-client PKCE design where appropriate.
