# Security design — identity, automation and API protection

## 1. Security objectives

The platform demonstrates least-privilege identity administration, controlled infrastructure change, explicit application assignment and token-based API authorisation. The goal is not simply to create accounts; it is to ensure identity lifecycle changes are traceable, scoped and verifiable across two identity providers.

## 2. Automation identities and least privilege

Terraform does not rely on a personal administrator's interactive session as its long-term automation identity.

**Microsoft Entra:** the provider authenticates using a service principal. Grant only the directory permissions required by the resources in the Entra root. The Phase 2 application-registration work uses the documented `Application.ReadWrite.OwnedBy` application permission and administrator consent. Do not replace this with broad tenant-wide roles unless a separately assessed requirement proves it necessary.

**Okta:** the automation integration uses OAuth 2.0 API Services with Private Key JWT authentication. The private key is held by the automation runner; the corresponding public key is registered with Okta. Grant only the API scopes required by the Terraform provider operations.

Separate provider identities reduce cross-system blast radius and make audit attribution clearer.

## 3. Secret and state protection

Treat all of the following as secrets or sensitive operational material:

- Entra client-secret values and Okta private keys.
- OAuth access tokens, refresh tokens and ID tokens.
- Terraform state and plan files where they contain identity attributes.
- Local environment files and shell histories containing credentials.
- CI logs that could expose environment values.

Store runner credentials in masked secret variables or an approved secret manager. Never commit them to Git. Keep state remote, restrict access to the backend, and enable state access auditing where supported. Secret masking is a defence in depth control, not permission to print a secret in a build log.

If a credential is exposed, revoke or rotate it, inspect recent use, update the secret store and verify the automation identity still has only the required permissions.

## 4. Source-control and deployment governance

The repository's GitOps workflow introduces multiple review points:

1. Feature branch isolates the proposed change.
2. Pull request exposes the exact source and roster diff.
3. CI checks formatting and Terraform validity.
4. Reviewer assesses business intent and resource impact.
5. Spacelift produces a remote plan using controlled credentials and state.
6. Manual confirmation prevents an unreviewed plan from applying automatically.
7. Post-apply verification confirms the actual identity-provider state.

A green CI run is not approval. A successful plan is not approval. A merged pull request does not itself prove the apply completed. Keep those states distinct.

Before confirmation, inspect every delete and replacement. A roster change can remove group memberships or deactivate a user; verify that this is intended and that the target identity is correct.

## 5. JML and RBAC controls

The HR roster is a declarative source for synthetic workforce identities. Stable keys should be used for Terraform resource addressing to avoid unintended recreation when rows are inserted or reordered.

- **Joiner:** verify account attributes, expected group membership and application assignment.
- **Mover:** verify the old role-based access is removed and new access is granted; do not only check additions.
- **Leaver:** verify access revocation in both providers and check that application assignments and group memberships no longer grant access.

The two identity-provider deployments are independent. A partial success must be recorded and reconciled; never assume that applying one root synchronises the other.

Use group-based access assignment where practical. Keep privileged access explicit and reviewable. Avoid granting broad application access just to simplify testing.

## 6. Authentication policy controls

The Entra root includes Conditional Access controls for MFA and legacy authentication blocking. The Okta root includes password, MFA and session policies.

Policy safety requires correct targeting:

- Confirm the policy is enabled and attached to the intended users/groups.
- Check priority and rule conditions.
- Stage changes against a controlled test population.
- Preserve a documented emergency-access path.
- Test both in-scope and out-of-scope users.
- Review sign-in logs after rollout.

A policy resource existing in Terraform does not prove that the intended population is protected. Policy evaluation and sign-in evidence are required.

## 7. OIDC and OAuth token boundaries

The Employee Portal uses the OIDC authorisation-code flow with PKCE. PKCE binds the authorisation code to the initiating client and is appropriate for a browser-facing public client that cannot safely protect a client secret.

The ID token is consumed by the portal to establish the user's authentication context. It must not be accepted by the HR API as an access token.

The HR API requires an access token whose audience is the HR API. The API validates:

- Cryptographic signature against trusted issuer signing keys.
- Expected issuer.
- Expected audience.
- Token expiry and relevant time claims.
- Delegated `Employees.Read` scope.
- Membership in an authorised group.

A token that passes cryptographic validation but lacks the required scope or group membership must still be denied. Return 401 for missing or invalid authentication and 403 for an authenticated caller who is not authorised, consistent with the implementation.

## 8. Signing keys and token validation

Use the issuer's OpenID Connect metadata and JWKS endpoint to obtain public signing keys. Select the key using the JWT key identifier and validate the signature using the expected algorithm. Account for key rotation; a permanently pinned single key can cause valid tokens to fail after rotation.

Do not decode a JWT and trust its claims without validating its signature. Claims are untrusted until cryptographic and semantic validation succeeds.

## 9. Monitoring and operational response

For a production deployment, correlate:

- GitHub pull-request and workflow history.
- Spacelift plan/apply records.
- Entra audit and sign-in logs.
- Okta system and sign-in logs.
- HR API authentication and authorisation outcomes.

Do not log full bearer tokens or private credentials. Log enough context to diagnose issuer/audience/scope/group failures without disclosing credentials or unnecessary personal data.

For suspected compromise, disable or revoke the affected automation credential, review audit activity, remove unexpected group or application assignments, rotate secrets, and redeploy the corrected configuration through the approved change path.

## 10. Security verification checklist

| Test | Expected control |
|---|---|
| Secret absent from Git history and logs | Credential hygiene |
| Terraform identity lacks unrelated admin permissions | Least privilege |
| Pull request requires review and CI | Change governance |
| Spacelift autodeploy disabled | Human apply gate |
| Joiner receives only intended group access | RBAC |
| Mover loses obsolete access | Privilege removal |
| Leaver loses application access in both IdPs | JML revocation |
| Legacy authentication blocked / MFA enforced | Strong authentication |
| ID token sent to HR API | Rejected |
| Expired or wrong-audience token sent to API | Rejected |
| Missing scope or group membership | 403 denied |
| Valid API token, scope and group | Allowed |

Related: [architecture](../architecture/README.md), [Phase 1 implementation](../../README.md), [Phase 2 implementation](../implementation/phase-2.md).
