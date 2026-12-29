# PeaceLab — Multi-IdP Identity & Access Management (IAM) as Code

Automated **Joiner–Mover–Leaver (JML)** identity lifecycle management, **Role-Based Access Control (RBAC)**, and **Zero-Trust authentication policies** across **Microsoft Entra ID** and **Okta**—driven from a single HR CSV source of truth (`entra/users.csv`) using **Terraform**, **GitHub Actions**, and **Spacelift**.

> **Why this project matters:** In modern enterprise environments, organizations rarely rely on a single Identity Provider (IdP). When HR onboards, transfers, or offboards an employee, manually updating accounts across multiple IdPs introduces human error, privilege creep, and orphaned accounts. This project solves that problem by treating identity configuration as declarative, version-controlled infrastructure with automated CI validation and human-approved GitOps deployments.

---

## Table of Contents

1. [System Architecture & Data Flow](#1-system-architecture--data-flow)
2. [Repository Layout](#2-repository-layout)
3. [Prerequisites & Tooling](#3-prerequisites--tooling)
4. [Step-by-Step Implementation Guide](#4-step-by-step-implementation-guide)
   - [Step 1: Workstation & CLI Tooling Setup](#step-1-workstation--cli-tooling-setup)
   - [Step 2: Modular Repository Architecture](#step-2-modular-repository-architecture)
   - [Step 3: HR CSV Data Model (Single Source of Truth)](#step-3-hr-csv-data-model-single-source-of-truth)
   - [Step 4: Microsoft Entra ID Service Principal & Least-Privilege API Permissions](#step-4-microsoft-entra-id-service-principal--least-privilege-api-permissions)
   - [Step 5: Declarative Entra ID User Provisioning (`csvdecode` & `for_each`)](#step-5-declarative-entra-id-user-provisioning-csvdecode--for_each)
   - [Step 6: Entra ID Security Groups & Dynamic RBAC Rules](#step-6-entra-id-security-groups--dynamic-rbac-rules)
   - [Step 7: Entra ID Enterprise App & Zero-Trust Conditional Access](#step-7-entra-id-enterprise-app--zero-trust-conditional-access)
   - [Step 8: Okta OAuth 2.0 API Services App (Private Key JWT Auth)](#step-8-okta-oauth-20-api-services-app-private-key-jwt-auth)
   - [Step 9: Cross-IdP Okta User & Group Synchronization](#step-9-cross-idp-okta-user--group-synchronization)
   - [Step 10: Okta OIDC Application & Role Assignment](#step-10-okta-oidc-application--role-assignment)
   - [Step 11: Okta Password, MFA & Global Session Policies](#step-11-okta-password-mfa--global-session-policies)
   - [Step 12: End-to-End Joiner–Mover–Leaver (JML) Lifecycle Testing](#step-12-end-to-end-joinermoverleaver-jml-lifecycle-testing)
   - [Step 13: GitHub Actions Continuous Integration (CI) Pipeline](#step-13-github-actions-continuous-integration-ci-pipeline)
   - [Step 14: GitOps Remote State & Human-Approved Applies with Spacelift](#step-14-gitops-remote-state--human-approved-applies-with-spacelift)
5. [Day-2 Operations: How to Run a Joiner, Mover, or Leaver](#5-day-2-operations-how-to-run-a-joiner-mover-or-leaver)
6. [Security & Governance Controls](#6-security--governance-controls)
7. [Screenshot Directory Checklist](#7-screenshot-directory-checklist)

---

## 1. System Architecture & Data Flow

```text
                       ┌──────────────────────────────────┐
                       │   HR Source of Truth             │
                       │   entra/users.csv                │
                       └─────────────────┬────────────────┘
                                         │
                   ┌─────────────────────┴─────────────────────┐
                   ▼                                           ▼
     ┌───────────────────────────┐               ┌───────────────────────────┐
     │   Microsoft Entra ID      │               │          Okta             │
     │   (entra/ root module)    │               │    (okta/ root module)    │
     ├───────────────────────────┤               ├───────────────────────────┤
     │ • Users (csvdecode)       │               │ • Users (csvdecode)       │
     │ • Dept Security Groups    │               │ • Department Groups       │
     │ • Dynamic Membership Grps │               │ • Automated Group Rules   │
     │ • IT Portal App Reg       │               │ • IT Portal OIDC Web App  │
     │ • Conditional Access MFA  │               │ • Password & MFA Policies │
     └─────────────┬─────────────┘               └─────────────┬─────────────┘
                   │                                           │
                   └─────────────────────┬─────────────────────┘
                                         │
                            Git Pull Request to main
                                         │
                   ┌─────────────────────┴─────────────────────┐
                   ▼                                           ▼
     ┌───────────────────────────┐               ┌───────────────────────────┐
     │   GitHub Actions CI       │               │   Spacelift GitOps        │
     ├───────────────────────────┤               ├───────────────────────────┤
     │ • terraform fmt -check    │               │ • Remote State Locking    │
     │ • terraform validate      │               │ • Speculative PR Plans    │
     │ • TFLint static analysis  │               │ • PR Plan Comments        │
     └───────────────────────────┘               │ • Manual Confirm Gate     │
                                                 └───────────────────────────┘

```

### Key Architectural Decisions

* **Single Source of Truth (`entra/users.csv`):** Both `entra/` and `okta/` read the exact same CSV file. One commit updates employee attributes, department memberships, and application access across both IdPs simultaneously.
* **Blast-Radius Isolation:** `entra/` and `okta/` are maintained as separate Terraform root modules with isolated state files. An API rate limit or provider issue in one IdP never blocks or corrupts state in the other.
* **Key-Based / Secretless Authentication:** Instead of static passwords or long-lived API tokens, Entra ID uses an Azure AD Service Principal (`sp-terraform-PeaceLab`) and Okta uses an OAuth 2.0 API Services application (`sp-terraform-PeaceLab-okta`) signed with an asymmetric RSA private key (`AuthorizationMode = "PrivateKey"`).
* **Shift-Left Quality & Human-in-the-Loop Governance:** GitHub Actions blocks malformed HCL before review, while Spacelift posts speculative `terraform plan` diffs directly onto Pull Requests and pauses before `terraform apply` until an engineer manually clicks **Confirm**.

---

## 2. Repository Layout

```text
IAM-Terraform/
├── .github/
│   └── workflows/
│       └── terraform-checks.yml     # Automated fmt, validate, and TFLint checks on PRs
├── docs/
│   └── images/                      # Architecture diagrams & step-by-step verification screenshots
├── entra/
│   ├── users.csv                    # Central HR employee roster (active workforce)
│   ├── providers.tf                 # AzureAD Terraform provider & authentication settings
│   ├── variables.tf                 # Tenant ID, primary domain, and password policy inputs
│   ├── users.tf                     # Entra ID user lifecycle via csvdecode() + for_each
│   ├── groups.tf                    # Department security groups & dynamic role groups
│   ├── apps.tf                      # PeaceLab IT Portal App Registration & RBAC assignments
│   └── conditional_access.tf        # Zero-Trust MFA enforcement & legacy auth block policies
├── okta/
│   ├── providers.tf                 # Okta provider configured for OAuth 2.0 Private Key JWT
│   ├── variables.tf                 # Okta org name, base URL, client ID, key ID, private key
│   ├── users.tf                     # Okta user provisioning reading ../entra/users.csv
│   ├── groups.tf                    # Okta department groups & attribute-driven group rules
│   ├── apps.tf                      # PeaceLab IT Portal OIDC app & group assignments
│   └── policies.tf                  # Password complexity, MFA enrollment & sign-on policies
└── README.md

```

---

## 3. Prerequisites & Tooling

* **Terraform CLI** (`>= 1.5.7`)
* **TFLint** (`>= 0.50.0`) for provider-aware static code analysis
* **Git & GitHub Account** (`PeaceLabportal/IAM-Terraform`)
* **Microsoft Entra ID Tenant** (with Global Administrator / Privileged Role Administrator access to register the automation Service Principal)
* **Okta Integrator / Developer Tenant** (`<OKTA_ORG>.okta.com`)
* **Spacelift Account** connected to GitHub for remote Terraform state management and GitOps runs

---

## 4. Step-by-Step Implementation Guide

---

### Step 1: Workstation & CLI Tooling Setup

**What we are doing:** Installing and verifying the local Infrastructure-as-Code toolchain (`terraform`, `git`, `tflint`) so all HCL code can be formatted, validated, and tested locally before pushing to GitHub.

```powershell
terraform -version
git --version
tflint --version

```

> 📸 **Screenshot:** `docs/images/step01-cli-tooling.png` — *Terminal output confirming Terraform, Git, and TFLint versions installed locally.*

---

### Step 2: Modular Repository Architecture

**What we are doing:** Structuring the repository into two isolated root modules (`entra/` and `okta/`) plus a `.github/workflows/` CI folder.

**Why we do it this way:** Putting Entra ID and Okta into separate root modules prevents state locking contention and limits blast radius. If a change only touches an Okta sign-on policy, Entra ID state is never touched.

```bash
mkdir -p entra okta .github/workflows docs/images

```

> 📸 **Screenshot:** `docs/images/step02-repo-structure.png` — *VS Code / Explorer view showing the clean separation of `entra/`, `okta/`, and `.github/workflows/`.*

---

### Step 3: HR CSV Data Model (Single Source of Truth)

**What we are doing:** Creating `entra/users.csv` to act as a simulated HRIS (Human Resources Information System) export. Every row represents an employee and drives account creation, group membership, and app access in both IdPs.

**Schema (`entra/users.csv`):**

```csv
username,first_name,last_name,display_name,department,job_title,usage_location,account_enabled
peace.ade,Peace,Ade,Peace Ade,IT,IAM Engineer,GB,true
abraham.oyes,Abraham,Oyes,Abraham Oyes,Engineering,Cloud Architect,GB,true
bisi.remi,Bisi,Remi,Bisi Remi,Finance,Financial Analyst,GB,true
grace.wumi,Grace,Wumi,Grace Wumi,HR,People Partner,GB,true
lee.temmy,Lee,Temmy,Lee Temmy,Operations,Operations Lead,GB,true
onyi.white,Onyi,White,Onyi White,Engineering,DevOps Engineer,GB,true
simmie.ade,Simmie,Ade,Simmie Ade,IT,Security Analyst,GB,true
tope.onij,Tope,Onij,Tope Onij,Finance,Payroll Specialist,GB,true
henry.olabiyi,Henry,Olabiyi,Henry Olabiyi,Engineering,Platform Engineer,GB,true

```

**Why each column matters:**

* `username`: Deterministic key used in Terraform `for_each` maps so renaming a user's display name or department never forces Terraform to destroy and recreate their account.
* `department` & `job_title`: Drive automatic RBAC group assignments in Entra ID and Okta.
* `usage_location`: Required by Microsoft Entra ID (`ISO 3166-1 alpha-2` country code such as `GB` or `US`) before licenses or certain Conditional Access controls can be applied.
* `account_enabled`: Enables clean soft-disable / suspension workflows prior to full account deletion.

> 📸 **Screenshot:** `docs/images/step03-users-csv.png` — *`entra/users.csv` open in the editor showing structured employee records.*

---

### Step 4: Microsoft Entra ID Service Principal & Least-Privilege API Permissions

**What we are doing:** Registering a dedicated machine identity (`sp-terraform-PeaceLab`) in Microsoft Entra ID so Terraform can authenticate non-interactively and manage users, groups, apps, and Conditional Access policies via Microsoft Graph.

1. In the **Microsoft Entra Admin Center**, navigate to **Identity → Applications → App registrations → New registration** and create **`sp-terraform-PeaceLab`**.
2. Under **API permissions → Add a permission → Microsoft Graph → Application permissions**, grant and admin-consent only the permissions required for IAM lifecycle management:
* `User.ReadWrite.All` (provision, update, and offboard users)
* `Group.ReadWrite.All` (create security/dynamic groups and manage memberships)
* `Application.ReadWrite.All` (register enterprise apps and assign roles)
* `Policy.ReadWrite.ConditionalAccess` (manage Zero-Trust Conditional Access policies)
* `Policy.Read.All` (read tenant policy baselines)


3. Generate a client secret (or OIDC federated credential) and configure `entra/providers.tf`.

**Why we do it this way:** Never run Terraform under a human Global Administrator's personal account. Using a dedicated Service Principal provides clear audit logs in Entra ID sign-in/audit trails and enforces least-privilege API scoping.

> 📸 **Screenshot:** `docs/images/step04-entra-service-principal.png` — *Entra Admin Center showing `sp-terraform-PeaceLab` with admin-consented Microsoft Graph application permissions.*

---

### Step 5: Declarative Entra ID User Provisioning (`csvdecode` & `for_each`)

**What we are doing:** Writing `entra/users.tf` to parse `users.csv` natively in HCL using `csvdecode()` and map each row by `username`.

```hcl
locals {
  users_raw = csvdecode(file("${path.module}/users.csv"))
  users     = { for u in local.users_raw : u.username => u }
}

resource "random_password" "entra_user" {
  for_each         = local.users
  length           = 20
  special          = true
  override_special = "!@#$%&*()-_=+[]{}?"
}

resource "azuread_user" "users" {
  for_each              = local.users
  user_principal_name   = "${each.value.username}@${var.domain_name}"
  display_name          = each.value.display_name
  given_name            = each.value.first_name
  surname               = each.value.last_name
  department            = each.value.department
  job_title             = each.value.job_title
  usage_location        = each.value.usage_location
  account_enabled       = tobool(each.value.account_enabled)
  password              = random_password.entra_user[each.key].result
  force_password_change = true
}

```

**Why `for_each` over `count`:** If you use `count` on a CSV list and delete row 3 (a Leaver), every subsequent employee shifts index (`3 → 2`, `4 → 3`), causing Terraform to destroy and recreate unaffected employees. Keying `for_each` on `u.username` guarantees that removing one employee affects **only** that employee's resource.

> 📸 **Screenshot:** `docs/images/step05-entra-users.png` — *Microsoft Entra Admin Center → Users blade showing all PeaceLab employees provisioned automatically by Terraform.*

---

### Step 6: Entra ID Security Groups & Dynamic RBAC Rules

**What we are doing:** Creating department-based security groups (`Engineering`, `Finance`, `IT`, `HR`, `Operations`) in `entra/groups.tf` and automatically binding employees to their respective department groups.

**Why we do it this way:** Permissions should never be granted directly to individual users. By binding users to department security groups based on `each.value.department`, moving a user from `Engineering` to `IT` in `users.csv` automatically revokes their Engineering access and grants IT access in a single `terraform apply`.

> 📸 **Screenshot:** `docs/images/step06-entra-groups.png` — *Entra Admin Center → Groups blade showing department security groups and automated member assignments.*

---

### Step 7: Entra ID Enterprise App & Zero-Trust Conditional Access

**What we are doing:**

1. **`entra/apps.tf`:** Registering the **PeaceLab IT Portal** application (`azuread_application` + `azuread_service_principal`) with `app_role_assignment_required = true` so only explicitly assigned department groups can sign in.
2. **`entra/conditional_access.tf`:** Enforcing Zero-Trust access policies (`azuread_conditional_access_policy`):
* **Require MFA for all users** accessing cloud apps (excluding emergency break-glass accounts).
* **Block legacy authentication protocols** (POP3, IMAP, SMTP, Basic Auth) that cannot enforce MFA.



**Why we do it this way:** Setting `app_role_assignment_required = true` eliminates default "all-tenant-users" access, while blocking legacy authentication closes the #1 credential-stuffing attack vector in Entra ID.

> 📸 **Screenshot:** `docs/images/step07-entra-app-ca.png` — *Entra Admin Center showing the PeaceLab IT Portal Enterprise App and Conditional Access policies.*

---

### Step 8: Okta OAuth 2.0 API Services App (Private Key JWT Auth)

**What we are doing:** Configuring machine-to-machine authentication for Okta (`<OKTA_ORG>.okta.com`) without static SSWS API tokens.

1. Generated a 2048-bit RSA key pair locally and registered the public key JWK on an Okta **API Services** app named **`sp-terraform-PeaceLab-okta`**.
2. Granted least-privilege OAuth scopes (`okta.users.manage`, `okta.groups.manage`, `okta.apps.manage`, `okta.policies.manage`, `okta.roles.manage`) and assigned the **Super Administrator** admin role to the service app.
3. Configured `okta/providers.tf` to authenticate via `AuthorizationMode = "PrivateKey"`.

**Why we do it this way:** Static Okta SSWS API tokens inherit the full permissions of the human user who created them and remain valid indefinitely as long as used every 30 days. OAuth 2.0 Private Key JWT authentication issues short-lived, scope-restricted access tokens signed cryptographically by Terraform at runtime.

> 📸 **Screenshot:** `docs/images/step08-okta-api-app.png` — *Okta Admin Console → Applications → `sp-terraform-PeaceLab-okta` showing Client ID, Public Key JWK, and OAuth scopes.*

---

### Step 9: Cross-IdP Okta User & Group Synchronization

**What we are doing:** Configuring `okta/users.tf` and `okta/groups.tf` to read `../entra/users.csv` directly:

```hcl
locals {
  users_raw = csvdecode(file("${path.module}/../entra/users.csv"))
  users     = { for u in local.users_raw : u.username => u }
}

```

* Creates matching `okta_user` profiles (`email`, `login`, `first_name`, `last_name`, `department`, `title`).
* Creates department groups (`okta_group`) and dynamic **Okta Group Rules** (`okta_group_rule`) that evaluate `user.department == "Engineering"` (and each department) to assign users automatically.

**Why we do it this way:** Reading `../entra/users.csv` guarantees zero schema drift between Entra ID and Okta. Both IdPs stay 100% synchronized from one file.

> 📸 **Screenshot:** `docs/images/step09-okta-users-groups.png` — *Okta Admin Console → Directory → People & Groups showing synchronized PeaceLab users and department groups.*

---

### Step 10: Okta OIDC Application & Role Assignment

**What we are doing:** Deploying the **PeaceLab IT Portal** OIDC web application (`okta_app_oauth`) in `okta/apps.tf` and assigning department groups (`okta_app_group_assignment`) so employees can authenticate via OpenID Connect.

> 📸 **Screenshot:** `docs/images/step10-okta-oidc-app.png` — *Okta Admin Console → Applications → PeaceLab IT Portal showing OIDC configuration and assigned department groups.*

---

### Step 11: Okta Password, MFA & Global Session Policies

**What we are doing:** Hardening Okta authentication posture in `okta/policies.tf`:

* **Password Policy (`okta_policy_password`):** Enforces minimum 14-character length, complexity requirements, password history, and account lockout after failed attempts.
* **MFA Enrollment Policy (`okta_policy_mfa`):** Requires phishing-resistant / authenticator-app MFA enrollment for all PeaceLab users.
* **Sign-On Policy (`okta_policy_signon`):** Enforces MFA verification and bounded session lifetimes.

> 📸 **Screenshot:** `docs/images/step11-okta-policies.png` — *Okta Admin Console → Security → Authenticators & Global Session Policy showing MFA enforcement.*

---

### Step 12: End-to-End Joiner–Mover–Leaver (JML) Lifecycle Testing

**What we are doing:** Validating the entire JML lifecycle across both Microsoft Entra ID and Okta by modifying only `entra/users.csv` and running `terraform plan` / `terraform apply`:

1. **Joiner Test (`henry.olabiyi`):** Added a new Engineering hire to `entra/users.csv`. Terraform automatically created Henry's Entra ID and Okta accounts, added him to both `Engineering` groups, and granted access to the PeaceLab IT Portal.
2. **Mover Test:** Changed an employee's `department` and `job_title` in `entra/users.csv`. Terraform updated their directory profile, removed them from their old department group, and added them to their new department group across both IdPs.
3. **Leaver Test (`casey.nguyen`):** Removed departed employee `casey.nguyen` from `entra/users.csv`. Terraform cleanly revoked group memberships, app assignments, and deprovisioned their accounts in both Entra ID and Okta.

> 📸 **Screenshot:** `docs/images/step12-jml-lifecycle.png` — *Terraform plan/apply output demonstrating Joiner creation, Mover group reassignment, and Leaver deprovisioning.*

---

### Step 13: GitHub Actions Continuous Integration (CI) Pipeline

**What we are doing:** Creating `.github/workflows/terraform-checks.yml` to run automated quality and security checks on every Pull Request and push to `main` across both `entra/` and `okta/`:

* `terraform fmt -check -recursive` — enforces consistent HCL formatting
* `terraform init -backend=false` — verifies provider & module resolution without needing backend credentials
* `terraform validate` — catches syntax errors, invalid attributes, and type mismatches
* `tflint` — catches provider-specific misconfigurations and deprecated syntax

> 📸 **Screenshot:** `docs/images/step13-github-actions-ci.png` — *GitHub Pull Request Checks tab showing green passing checks for `terraform fmt`, `terraform validate`, and `TFLint`.*

---

### Step 14: GitOps Remote State & Human-Approved Applies with Spacelift

**What we are doing:** Migrating from local state execution to **Spacelift** (`peacelab-okta` stack) for encrypted remote state management, state locking, speculative Pull Request plans, and human-gated deployments.

#### Stack Configuration (`peacelab-okta`)

* **Repository & Branch:** `PeaceLabportal/IAM-Terraform` (`main`)
* **Project Root:** `okta`
* **Additional Project Globs:** `entra/users.csv` *(ensures edits to `users.csv` outside `okta/` still trigger Okta speculative plans)*
* **Magic Label:** `github-comment` *(posts full `terraform plan` diffs directly as comments on GitHub PRs)*
* **Terraform Version:** `1.5.7` with **Manage state = On** and **Enable secret masking = On**
* **Autodeploy:** **Off** *(forces every merge to `main` to pause at `Unconfirmed` until an operator reviews the plan and clicks **Confirm**)*
* **State Migration:** Locked the stack, imported existing local `okta/terraform.tfstate` via **State history → Import state**, and unlocked the stack so Spacelift adopted existing Okta resources with zero downtime.

> 📸 **Screenshot 14A:** `docs/images/step14a-spacelift-stack-summary.png` — *Spacelift `peacelab-okta` stack configuration showing `Project root = okta`, `Additional project globs = entra/users.csv`, `github-comment` label, and `Autodeploy = Off`.*
> 📸 **Screenshot 14B:** `docs/images/step14b-spacelift-state-import.png` — *Spacelift State history & Resources view after importing `okta/terraform.tfstate`.*
> 📸 **Screenshot 14C:** `docs/images/step14c-spacelift-pr-plan.png` — *Speculative `terraform plan` output posted on a GitHub PR and awaiting human confirmation in Spacelift.*

---

## 5. Day-2 Operations: How to Run a Joiner, Mover, or Leaver

Once configured, operators never need to log into the Entra ID or Okta admin portals to manage user access:

1. **Create a feature branch:**
```bash
git checkout main
git pull origin main
git checkout -b jml/onboard-or-offboard-user

```


2. **Edit `entra/users.csv`:**
* **Joiner:** Append a new employee row.
* **Mover:** Update the employee's `department` or `job_title` column.
* **Leaver:** Set `account_enabled` to `false` (for immediate suspension) or delete the employee's row (for full deprovisioning).


3. **Commit, push, and open a Pull Request:**
```bash
git add entra/users.csv
git commit -m "JML: update workforce roster"
git push -u origin jml/onboard-or-offboard-user

```


4. **Review Automated Checks:**
* Confirm **GitHub Actions** passes `fmt`, `validate`, and `tflint`.
* Inspect the **Spacelift speculative plan** comment on the PR to verify exact additions, modifications, or deletions.


5. **Merge & Approve Apply:**
* Merge the PR into `main`.
* Open the **Spacelift** tracked run and click **Confirm** to apply the changes to production.



---

## 6. Security & Governance Controls

| Control Area | Implementation | Risk Mitigated |
| --- | --- | --- |
| **Credential Hygiene** | `.gitignore` excludes `*.tfstate`, `*.tfvars`, `*.pem`, and `.terraform/`; secrets stored encrypted in Spacelift with secret masking enabled | Prevents credential & state leakage in Git history or CI logs |
| **Non-Human Auth** | Entra Service Principal + Okta OAuth 2.0 Private Key JWT (`AuthorizationMode = "PrivateKey"`) | Eliminates static long-lived admin tokens and personal admin credential coupling |
| **Zero-Trust Access** | Conditional Access MFA + Legacy Auth block (Entra); Password + MFA + Session Policies (Okta) | Blocks credential stuffing, password spray, and unauthorized app sign-ins |
| **Separation of Duties** | PR review + GitHub Actions CI + Spacelift `Autodeploy = Off` manual confirmation gate | Prevents unreviewed or accidental destructive changes (`terraform destroy`) |
| **Deterministic Identity Keys** | `for_each` keyed on immutable `username` rather than list index `count` | Prevents accidental account recreation when rows are added/removed in `users.csv` |

---

## 8. Important Implementation Notes

This README documents the lab design and configuration described in the project notes. Before treating the repository as production-ready, verify provider resource arguments and permissions against the versions actually pinned in your Terraform configuration.

- Confirm the Entra and Okta provider schemas and resource names against the installed provider versions.
- Review whether each API permission and Okta OAuth scope is the minimum required for the resources being managed.
- Use workload identity federation or another supported short-lived credential mechanism where possible; protect any required private key outside the repository.
- Treat removal of a user from the CSV as a potentially destructive Terraform change. Review the plan and confirm the required retention, suspension, and deletion behaviour before applying.
- Test Conditional Access and sign-on policies with emergency-access arrangements and a controlled test population before broad enforcement.
- Keep Terraform state encrypted, access-controlled and backed up. Never commit state files or secret-bearing variable files.

## 9. Project status and evidence

Phase 1 implements the multi-IdP JML foundation, RBAC, provider automation, CI and governed Terraform deployment. Phase 2 extends the platform with Entra GitOps, an employee hire workflow, OIDC sign-in and a protected HR API.

Continue with the [Phase 2 step-by-step implementation guide](docs/implementation/phase-2.md). The per-component runbooks are available for [Entra](entra/README.md), [Okta](okta/README.md), [Employee Portal](employee-portal/README.md) and the [HR API](hr-api/README.md).

See [architecture](docs/architecture/README.md), [security](docs/security/README.md) and [verification](tests/README.md) for the operational design and test procedures.
