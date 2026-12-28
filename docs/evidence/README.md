# Screenshot evidence index

## Source set

The working conversation contains 222 screenshot files uploaded between 8 and 13 December 2026. They include:
- terminal and editor evidence for Terraform and Python work;
- Microsoft Entra ID users, groups, enterprise applications and API permissions;
- Okta API Services, OIDC application and policy configuration;
- Spacelift stack setup, environment variables, state and PR plan/apply screens;
- GitHub Actions and pull-request checks;
- employee portal and HR API implementation/testing.

## Original filenames

The source filenames are timestamped as `Screenshot YYYY-MM-DD HHMMSS.webp` or `.png`. They are preserved in the original upload set and should be mapped to the corresponding stage before being renamed or embedded in stage guides.

## Stage-specific image naming convention

Use the following stable names for curated, reviewed images:

| Stage | Evidence filename |
|---|---|
| 01 | `step01-cli-tooling.png` |
| 02 | `step02-repo-structure.png` |
| 03 | `step03-users-csv.png` |
| 04 | `step04-entra-service-principal.png` |
| 05 | `step05-entra-users.png` |
| 06 | `step06-entra-groups.png` |
| 07 | `step07-entra-app-ca.png` |
| 08 | `step08-okta-api-app.png` |
| 09 | `step09-okta-users-groups.png` |
| 10 | `step10-okta-oidc-app.png` |
| 11 | `step11-okta-policies.png` |
| 12 | `step12-jml-lifecycle.png` |
| 13 | `step13-github-actions-ci.png` |
| 14A | `step14a-spacelift-stack-summary.png` |
| 14B | `step14b-spacelift-state-import.png` |
| 14C | `step14c-spacelift-pr-plan.png` |
| 15A–15H | Entra Spacelift stack wizard, source, vendor, behaviour, hooks, roles, optional steps and summary |
| 16 | Employee Portal OIDC and PKCE configuration / sign-in evidence |
| 17A | HR API app registration, Employees.Read scope and consent evidence |
| 17B | HR API token validation and authorised/unauthorised test evidence |

## Publication and privacy checks

Before publishing an image, inspect it for:
- tenant, subscription, directory and application identifiers that should not be public;
- email addresses, names or other personal information;
- access tokens, secrets, private keys, client secrets or recovery codes;
- local filesystem paths or other personal workstation details.

Redact secrets and personal information. Never commit `terraform.tfstate`, credentials, private keys or real employee rosters. Architecture illustrations must be labelled as diagrams, not screenshots.

## Current repository status

This index records the source screenshot set and the agreed naming convention. It is not a claim that all 222 binary image files have already been committed to GitHub. Each curated image should be added under `docs/images/` after review and mapped to its stage guide.


## Original uploaded screenshot filenames

The timestamped inventory of all 222 source screenshots is available in [original-screenshot-inventory.md](original-screenshot-inventory.md). The images themselves remain to be transferred and reviewed before publication.
