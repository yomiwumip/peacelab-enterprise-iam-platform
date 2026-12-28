# Okta Terraform root

This directory manages Okta users, groups, OIDC applications and authentication policies independently from the Entra Terraform root.

The project record describes an OAuth 2.0 API Services application using Private Key JWT, shared-roster user/group synchronisation, OIDC application assignments, and password/MFA/session policies.

Reconcile provider versions and configuration with the last known working source before planning. Keep Okta state separate from Entra state. Never commit private keys, tokens, secrets, state files or real employee data.
