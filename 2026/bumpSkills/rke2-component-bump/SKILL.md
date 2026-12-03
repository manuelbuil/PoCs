---
name: rke2-component-bump
description: Orchestrates the complete end-to-end component bump workflow in RKE2 starting from a user-provided image tag. Coordinates verify-suse-registry, rke2-charts-package-bump, and rke2-backport-generator using rke2-constants and rke2-init-identity.
---

# RKE2 Component Bump Orchestrator Skill

This orchestrator skill coordinates the complete end-to-end workflow for bumping any packaged Helm chart or container image in **RKE2** (`rancher/rke2`). It orchestrates specialized atomic skills (`verify-suse-registry`, `rke2-charts-package-bump`, `rke2-backport-generator`, and `rke2-init-identity`), drawing shared configuration, branch matrices, and component rules from **`rke2-constants`**.

---

## 1. Core Mandates

1. **NEVER AUTOMERGE PRS**: All PRs on `rke2-charts` and `rke2` must remain open for human review and merge.
2. **GIT IDENTITY & DCO**: All commits must use author identity and DCO `Signed-off-by` from `rke2-constants` (configured via `rke2-init-identity`).
3. **NO FORCE PUSHING**: `git push --force` or `git push -f` is strictly forbidden.
4. **SSH FOR GIT REMOTES**: Use `GIT_SSH_COMMAND=ssh` for remote pushes.
5. **METADATA RULES**:
   - Milestone: Active release cycle from `rke2-constants` (e.g., `2026-12 Release Cycle` -> `373`).
   - Assignee: Configured assignee from `rke2-constants`.
   - Master PR description must link master issue under `#### Linked Issues ####`.
   - Backport issues must link master issue: `Backport: https://github.com/rancher/rke2/issues/<MASTER_ISSUE_NUMBER>`.
   - Backport PRs must link backport issue and master PR.

---

## 2. 3-Step Orchestrated Workflow

```
User provides Component & Image Tag
              │
              ▼
   [Prerequisite: rke2-init-identity]
   (If identity is not yet confirmed)
              │
              ▼
   Step 1: verify-suse-registry
   (Halt immediately if 404)
              │
              ▼
   Step 2: rke2-charts-package-bump
   (Open PR on rke2-charts main-source -> PAUSE for human merge & CI release)
              │
              ▼
   Step 3: rke2 Master & Backports
   ├── Create Master Issue & Master PR (validate-charts)
   └── Delegate to rke2-backport-generator (active branches from rke2-constants)
```

---

### Step 1: Verify Image Tag in SUSE Registry
*Skill delegate: `verify-suse-registry`*

```bash
crane digest registry.suse.com/rancher/<IMAGE_NAME>:<IMAGE_TAG>
```
- If image tag does not exist (HTTP 404), **STOP immediately** and alert the user.

---

### Step 2: Update `rke2-charts` & Await Merge
*Skill delegate: `rke2-charts-package-bump`*

1. Identify package name(s) from `rke2-constants:CHEAT_SHEET`.
2. Branch from `upstream/main-source` in `rke2-charts`.
3. In `packages/<PACKAGE_NAME>/`:
   - Increment `packageVersion` in `package.yaml`.
   - Update image tag in `generated-changes/patch/values.yaml.patch`.
   - Update `appVersion` in `templates/crd-template/Chart.yaml` (if applicable).
   - If the component maintains multiple packages across branches (e.g., Traefik), update all relevant packages.
4. Commit with `-s`, push, and open PR on `rancher/rke2-charts` targeting `main-source`.
5. **PAUSE & AWAIT MERGE**: Present the PR link to the user. Wait for human merge and for CI to publish the new chart version(s) to `main` / assets.

---

### Step 3: Create Master Issue, Master PR, and All Backports in `rke2`

#### 3A. Confirm Published Chart Version(s)
Verify the asset download URL returns HTTP 200:
```bash
curl -sf -I https://rke2-charts.rancher.io/assets/<component>/<component>-<version>.tgz
```

#### 3B. Create Master Tracking Issue & Master PR
1. Obtain active release milestone and assignee from `rke2-constants`.
2. Create Master Issue:
   - **Title**: `Bump <Component> to <Version/Tag>`
   - **Assignee**: `rke2-constants:DEFAULT_ASSIGNEE`
   - **Milestone**: Active release milestone ID
3. Create Master PR:
   ```bash
   cd /path/to/rke2
   GIT_SSH_COMMAND=ssh git fetch upstream master
   git checkout -b bump-<component>-<tag> upstream/master
   ```
   - Update `charts/chart_versions.yaml` and `scripts/build-images` following `rke2-constants:CHEAT_SHEET`.
   - Validate: `bash scripts/validate-charts`.
   - Commit: `git commit -a -s -m "Bump <Component> to <Version/Tag>"`
   - Push: `GIT_SSH_COMMAND=ssh git push git@github.com:rancher/rke2.git bump-<component>-<tag>`
   - Open PR targeting `master` linking master issue under `#### Linked Issues ####`.

#### 3C. Generate Backports
*Skill delegate: `rke2-backport-generator`*

Invoke `rke2-backport-generator` using the active release branches defined in `rke2-constants` (`release-1.37`, `release-1.36`, `release-1.35`):
- For each branch: create backport issue with `kind/backport` -> checkout branch -> apply chart version & image tag -> run `scripts/validate-charts` -> commit with `-s` -> push -> open backport PR.

---

## 3. Shared Reference & Cheat Sheet
See **`rke2-constants`** for:
- Maintained release branch matrix.
- Remote endpoints and registries.
- Component mapping cheat sheet (Traefik, Cilium, CoreDNS, Metrics Server, Snapshot Controller, vSphere CPI, Ingress-NGINX).
