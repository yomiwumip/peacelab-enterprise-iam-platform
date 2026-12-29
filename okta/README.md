# Okta — implementation runbook

This directory contains the Okta Terraform root. It provisions the Okta side of the multi-identity-provider demonstration independently from Microsoft Entra ID. The separation is deliberate: each provider has its own credentials, provider configuration, state and deployment boundary, while the identity roster supplies consistent workforce attributes.

> Use synthetic employee data only. Replace placeholders with values from your own Okta developer or workforce tenant. Never commit an API private key, client secret, access token or state file.

## 1. What the Okta root manages

The recorded Phase 1 implementation covers four areas:

1. A machine-to-machine OAuth 2.0 API Services integration using Private Key JWT authentication.
2. Workforce user and group configuration based on the shared synthetic HR roster.
3. An OIDC application and group-based role assignment.
4. Password, MFA and global session policies.

This models a common enterprise pattern: a non-human automation identity manages directory configuration, workforce users are provisioned declaratively, and end-user access is governed by application assignments and sign-on policy.

## 2. Prerequisites and provider context

From the repository root, inspect the Okta root and verify the local toolchain:

```bash
terraform version
git status --short
find okta -maxdepth 2 -type f -print
```

Use the Terraform version pinned by the project. Configure the Okta provider credentials in the shell or remote runner, not in source control. The exact environment variable names must match the provider block in this repository. Inspect that block before exporting values:

```bash
grep -Rni 'provider "okta"\|OKTA_' okta
```

Set the organisation URL, client identifier and private-key material according to the provider configuration. If the implementation uses a PEM key, store it as a masked/secure value in the runner. Do not paste a PEM block into a committed `.tfvars` file.

## 3. API Services integration and Private Key JWT

The automation client is an OAuth 2.0 API Services integration. It authenticates using a signed JWT assertion (Private Key JWT) rather than a long-lived administrator API token. The private key remains with the automation runner; the corresponding public key is registered with the Okta integration.

The provider configuration uses the private-key authorisation mode (recorded as `AuthorizationMode = "PrivateKey"`). This provides stronger separation between the automation identity and a human administrator account.

Before using the integration, verify:

- The integration is the intended API Services application, not an OIDC end-user client.
- The registered public key corresponds to the private key configured in the runner.
- The integration has only the Okta API scopes required by the Terraform resources.
- The admin has granted the required scopes.
- The organisation URL and issuer context point to the intended tenant.

If token acquisition fails, check key pairing, PEM formatting, client ID, issuer and clock synchronisation before broadening permissions.

## 4. Workforce user and group provisioning

The Okta user and group configuration is designed to mirror the workforce attributes used by Entra. This is not a claim that the two providers share a single state or that a change is automatically synchronised between them. The same approved roster change is evaluated by each provider's Terraform root and each deployment is independently governed.

Review the source roster and the Okta resource expressions before changing a user:

```bash
grep -Rni 'csvdecode\|for_each\|okta_user\|okta_group' .
```

For a joiner, add the synthetic employee to the roster source consumed by the Terraform code and inspect the plan for the expected user and group resources. For a mover, update the role or department attributes that determine group mapping, then verify both additions and removals. For a leaver, inspect the planned deactivation/deletion behaviour and ensure access is removed in line with the lifecycle design.

The Terraform plan should be reviewed for unintended replacement. A user resource keyed by a stable username is easier to reason about than one keyed by a positional list index.

## 5. OIDC application and role assignment

The OIDC application represents the end-user sign-in integration. It is distinct from the API Services client used by Terraform. Review the application settings in code for the intended grant type, redirect URI, sign-in mode and assignment requirements.

Group assignment is used to make application access explicit. Check that the intended group is assigned to the application and that role or group claims are configured consistently with the application design. Do not grant every user access merely to make a test sign-in succeed.

After apply, verify the application in the Okta Admin Console:

1. Open **Applications → Applications** and select the PeaceLab OIDC application.
2. Confirm the sign-in method and redirect URI.
3. Review **Assignments** and verify the intended group.
4. Inspect the sign-on policy attached to the application.
5. Test with a synthetic user who should be assigned and one who should not.

## 6. Password, MFA and session policies

The Phase 1 configuration includes password, MFA and global session policy controls. These controls are complementary:

- Password policy governs password length, complexity, history and related lifecycle settings.
- MFA policy determines when additional factors are required.
- Session policy constrains session lifetime and reauthentication behaviour.

A policy existing in Terraform does not prove it is attached to the correct group or application. Confirm the policy's priority, target population and rule conditions in the Okta Admin Console. Test both an in-scope user and a user outside the target group.

Policy changes can lock out legitimate users. Stage changes against a controlled test group, preserve an administrative recovery route and review the impact before applying tenant-wide settings.

## 7. Validate and deploy

Run the checks from the Okta root:

```bash
cd okta
terraform fmt -recursive
terraform init
terraform validate
terraform plan
```

Review the plan for unexpected deletion, replacement or broad policy changes. In the recorded GitOps approach, changes are reviewed through GitHub and applied through the governed Spacelift workflow. Keep the Entra and Okta runs distinct and confirm each provider's plan before its apply.

Do not run an unreviewed `terraform destroy` or bypass a manual approval gate to clear drift.

## 8. Joiner, mover and leaver verification

| Lifecycle event | Change to validate | Okta evidence |
|---|---|---|
| Joiner | User created and expected groups assigned | User profile, status and group membership |
| Mover | Role-related group membership changes | Old membership removed, new membership added |
| Leaver | Access is disabled or removed according to lifecycle design | User status, app assignment and group access |
| OIDC access | Only assigned users can use the app | Positive and negative sign-in test |
| Policy enforcement | Password/MFA/session requirements apply | Sign-on policy evaluation and sign-in behaviour |

Cross-check the same employee's expected lifecycle result in Entra and Okta. Independent provider applies can finish at different times; record and resolve partial failure rather than assuming both sides succeeded.

## 9. Troubleshooting

| Symptom | Likely cause | Investigation |
|---|---|---|
| OAuth token request fails | Incorrect private key, public-key mismatch or client ID | Check PEM formatting, key registration and integration identifier |
| Insufficient scope | API Services integration lacks required scope or admin consent | Compare provider operations with granted scopes |
| User not created | Roster source or key mismatch | Inspect the exact file consumed by the Terraform expression and the plan |
| App user cannot sign in | Missing assignment, redirect URI mismatch or policy denial | Check app assignment, redirect URI and sign-on policy evaluation |
| MFA not prompted | Policy not attached, wrong priority or user outside target group | Inspect policy targeting and test with an in-scope account |
| Unexpected deletion | Roster row removed or mapping changed | Review the plan and restore the intended source data before apply |

## 10. Related guides

- [Phase 1 implementation](../README.md)
- [Phase 2 implementation](../docs/implementation/phase-2.md)
- [Microsoft Entra ID](../entra/README.md)
- [Architecture](../docs/architecture/README.md)
- [Security design](../docs/security/README.md)
