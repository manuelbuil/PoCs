---
name: rke2-charts-package-bump
description: Manages updating component packages in the rke2-charts repository (rancher/rke2-charts), including incrementing package versions, updating image tags in patches, pushing branches, and creating PRs on main-source.
---

# RKE2-Charts Package Bump Skill

This atomic skill handles updating, patching, and opening Pull Requests for packages in the **`rke2-charts`** repository (`rancher/rke2-charts`).

---

## 1. Core Mandates

1. **NEVER AUTOMERGE PRS**:
   - Under no circumstances should this skill or any agent attempt to automatically merge any created Pull Request.
   - All PRs must remain open for human maintainers to review, approve, and merge.
2. **GIT IDENTITY & DCO**:
   - Always commit with proper git identity (e.g., `Manuel Buil <mbuil@suse.com>`).
   - Every commit **MUST** include a DCO `Signed-off-by` trailer (`git commit -s`).
3. **NO FORCE PUSHING**:
   - `git push --force` or `git push -f` is strictly forbidden.
4. **SSH FOR GIT REMOTES**:
   - Always ensure `GIT_SSH_COMMAND=ssh` is prefixed to remote git operations when pushing to `git@github.com:rancher/rke2-charts.git`.
5. **TARGET BRANCH**:
   - All chart package updates target the **`main-source`** branch on `rancher/rke2-charts`.

---

## 2. Inputs

- **`PACKAGE_NAME`**: Name of the directory in `packages/` (e.g., `rke2-traefik`, `rke2-traefik-1.34-1.36`, `rke2-cilium`, `rke2-coredns`).
- **`IMAGE_TAG`**: New container image tag (e.g., `v3.7.20-build20261125`).
- **`UPSTREAM_CHART_VERSION`** *(Optional)*: If the upstream Helm chart itself is also being updated (e.g., `42.4.1`).

---

## 3. Execution Steps

### Step 1: Sync `main-source` & Checkout Branch
```bash
cd /path/to/rke2-charts
GIT_SSH_COMMAND=ssh git fetch upstream main-source
git checkout main-source
git merge upstream/main-source

git checkout -b bump-<component>-<tag> main-source
```

### Step 2: Update Package Configuration
Navigate to `packages/<PACKAGE_NAME>/`:

1. **`package.yaml`**:
   - If bumping image only: Increment `packageVersion` by 1 (e.g., `packageVersion: 01` -> `02`).
   - If bumping upstream chart: Update `url` to point to the new `.tgz` and set `packageVersion: 01`.
2. **Patch Files (`generated-changes/patch/values.yaml.patch`)**:
   - Locate the image tag line and update to `$IMAGE_TAG`.
3. **CRD Template (`templates/crd-template/Chart.yaml`)** *(if present)*:
   - Update `appVersion` to match upstream semver (e.g., `v3.7.20`).
   - If upstream chart version changed, update `version:` to match.
4. **Multi-package Support**:
   - If the component maintains multiple packages across branches (consult `rke2-constants` cheat sheet, e.g., `packages/rke2-traefik` and `packages/rke2-traefik-1.34-1.36`), apply the version/tag updates across all relevant package directories.

### Step 3: Regenerate Patches (Only if Upstream Chart Version Changed)
If the upstream chart archive URL changed in `package.yaml`:
```bash
env PACKAGE=<PACKAGE_NAME> ./bin/charts-build-scripts prepare
env PACKAGE=<PACKAGE_NAME> ./bin/charts-build-scripts patch
env PACKAGE=<PACKAGE_NAME> ./bin/charts-build-scripts clean
rm -f packages/<PACKAGE_NAME>/generated-changes/overlay/*.orig
```

### Step 4: Verify Diff & Commit
```bash
git diff
git commit -a -s -m "Bump <Component> to <IMAGE_TAG>"
```

### Step 5: Push Branch & Open PR
```bash
GIT_SSH_COMMAND=ssh git push git@github.com:rancher/rke2-charts.git bump-<component>-<tag>
```

- Open Pull Request on `rancher/rke2-charts`:
  - **Base**: `main-source`
  - **Head**: `bump-<component>-<tag>`
  - **Title**: `Bump <Component> to <IMAGE_TAG>`
  - **Body**: `Bump <Component> image tag to <IMAGE_TAG> in <PACKAGE_NAME> package.`

### Step 6: PAUSE & AWAIT MERGE
- Clearly present the PR link to the user:
  ```
  PR has been opened on rancher/rke2-charts: <PR_URL>
  Please manually review and merge it. Once merged and CI publishes the new chart version(s), let me know to proceed.
  ```
- **Halt execution**: Do not proceed to RKE2 master or backport PRs until the `rke2-charts` PR is merged and CI finishes publishing assets to `rke2-charts` `main` branch.
