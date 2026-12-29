# Microsoft Entra ID

The Entra Terraform root manages workforce identity resources and application configuration independently from the Okta root.

## Scope

- Service-principal-based Terraform authentication
- User provisioning from the synthetic HR identity roster
- Security groups and group-based access mapping
- Employee Portal enterprise application
- HR API application registration and delegated `Employees.Read` scope
- Conditional Access configuration

## Engineering considerations

Use deterministic identity keys and review changes to user and group membership before applying. Keep provider permissions narrowly scoped. Conditional Access changes should be staged carefully to avoid unintended account lockout.

Configure tenant-specific values through secure environment variables or an approved secret store. Do not commit state, credentials, private keys, client secrets or real employee data.
