# Verification and test runbook

This directory describes how to verify the platform across Terraform configuration, JML lifecycle behaviour, GitOps delivery, OIDC sign-in and API authorisation. Verification must cover both positive and negative paths. A successful deployment alone does not prove that access is correct.

## 1. Test layers

| Layer | Primary question | Evidence |
|---|---|---|
| Static Terraform | Is the configuration syntactically valid and formatted? | fmt, validate and CI results |
| Plan review | Does the proposed change match the intended lifecycle event? | Terraform plan and reviewer decision |
| Provider state | Did the intended user, group and app objects appear? | Entra and Okta admin views/audit records |
| JML | Did access change correctly for joiner, mover and leaver? | Before/after membership and account status |
| OIDC | Can an assigned user authenticate to the portal? | Browser flow and selected ID-token claims |
| API authentication | Does the API reject missing/invalid/wrong-audience tokens? | HTTP 401 results |
| API authorisation | Does the API enforce scope and group membership? | HTTP 403 and 200 results |

## 2. Terraform static checks

Run each root independently. For Entra:

```bash
cd entra
terraform fmt -recursive
terraform init
terraform validate
terraform plan
```

For Okta:

```bash
cd okta
terraform fmt -recursive
terraform init
terraform validate
terraform plan
```

The backend and provider credentials must match the environment being tested. Do not mix local state with the governed remote state. Review each plan for unexpected deletes, replacements, broad policy changes or privilege expansion.

## 3. Pull-request and GitOps checks

For a representative change:

1. Create a feature branch from main.
2. Change only the relevant roster or Terraform input.
3. Run formatting and validation.
4. Commit and push the branch.
5. Open a pull request.
6. Confirm repository hygiene and Terraform checks complete.
7. Review the diff and plan.
8. Merge only after review.
9. Review the Spacelift tracked run.
10. Manually confirm only after validating the proposed resource changes.
11. Verify the provider state after apply.

Check Entra and Okta separately. The two roots have independent plans and apply outcomes.

## 4. Joiner test

Use a synthetic test identity. Add the employee to the CSV file actually consumed by Terraform; the recorded implementation reads `entra/users.csv`. Keep `users.yaml` consistent where the workflow expects both representations, but do not assume a YAML-only change provisions a user.

Expected checks:

- New user resource appears in the plan.
- Stable Terraform key is based on username.
- Expected security groups are assigned.
- Unrelated users are not recreated.
- Entra and Okta each show the expected account after their own apply.
- Enterprise application assignment is limited to the intended group.

The Phase 2 demonstration used a synthetic hire (Jordan Lee) and showed that editing YAML alone did not produce a Terraform change because the active expression decoded the CSV. This is a useful test of verifying the actual data source rather than assuming filenames are interchangeable.

## 5. Mover test

Change the synthetic employee's department or role attribute that drives group-based RBAC. Review both additions and removals in the plan.

Expected checks:

- New role group membership is added.
- Obsolete group membership is removed.
- User object is not unexpectedly replaced.
- Application access reflects the new group assignment.
- Both providers converge after their independent applies.

## 6. Leaver test

Use a synthetic identity and follow the configured leaver lifecycle. Do not remove a real employee from a production tenant for a portfolio demonstration.

Expected checks:

- Account access is disabled or removed according to the Terraform lifecycle code.
- Group memberships no longer grant access.
- Enterprise application assignments no longer grant access.
- The same lifecycle result is achieved in both IdPs.
- The plan does not affect unrelated identities.

## 7. OIDC sign-in test

Run the Employee Portal MSAL client after the Entra app registration is applied. Test with an assigned user and an unassigned user.

For an assigned user, confirm browser authentication completes and the client receives an ID token for its own audience. Inspect selected claims such as `iss`, `aud`, `tid` and `oid`; do not publish the token itself.

For an unassigned user, confirm the enterprise application assignment or policy prevents access as configured.

## 8. HR API security test matrix

Start the Flask API in one terminal and run the client/test requests in another. The expected outcomes are:

| Case | Credential | Expected |
|---|---|---|
| Missing token | No bearer token | 401 |
| Invalid token | Malformed, expired or invalid signature | 401 |
| Wrong audience | ID token or token for another API | 401 |
| Missing scope | Valid API access token without `Employees.Read` | 403 |
| Wrong group | Valid API token and scope, caller outside authorised group | 403 |
| Allowed caller | Valid API token, scope and group | 200 |

The Phase 2 exercise includes five API security tests. Preserve both positive and negative cases; a test suite containing only a successful call is insufficient.

## 9. Troubleshooting test failures

- **Terraform plan has no change:** verify the file actually consumed by the root and confirm the current branch/worktree.
- **Unexpected replacement:** inspect resource keys and immutable attributes before apply.
- **User absent in one IdP:** check that provider's run independently; do not infer cross-provider success.
- **OIDC redirect error:** compare the exact redirect URI registered in Entra and configured locally.
- **API 401:** check bearer header, token type, signature, issuer, audience and expiry.
- **API 403:** check delegated scope and authorised group membership.
- **CI failure:** reproduce the exact failing command locally; do not bypass the check without understanding the cause.

## 10. Completion criteria

A test cycle is complete only when the intended change is visible in both provider systems, the application access result is verified, the API positive and negative tests behave as expected, and the GitHub/Spacelift change history records the approved deployment.
