# Microsoft Entra Terraform root

This directory manages Entra users, groups, enterprise applications, delegated permissions and Conditional Access as an independent Terraform root and state boundary.

The project record describes a central HR roster at entra/users.csv, provisioning via csvdecode and for_each, security groups, a PeaceLab Employee Portal registration and a PeaceLab HR API registration exposing Employees.Read.

Reconcile configuration with the last known working source and provider versions before applying. Use a non-production tenant and least-privilege credentials. Never commit state, tfvars, private keys, client secrets or real employee data.
