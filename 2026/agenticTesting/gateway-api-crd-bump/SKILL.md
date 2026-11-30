---
name: gateway-api-crd
description: Automates bumping gateway-api CRDs for K3s and RKE2. Use this skill when asked to perform a gateway-api-crd bump or update on K3s, RKE2, k3s-charts, or rke2-charts, including creating master issues, PRs, and backports.
---

# Gateway-API Bump Automation Skill

This skill automates the process of updating Gateway API CRDs across K3s, RKE2, `k3s-charts`, and `rke2-charts`.

The entire process is driven by:
- **$GATEWAY_API_VERSION**: Tag format with `v` prefix (e.g., `v1.6.2`).
- **$GATEWAY_API_SEMVER**: Version string without `v` prefix (e.g., `1.6.2`).
- **$MILESTONE**: Target GitHub release milestone (e.g., `2026-10 Release Cycle`). Always ask the user for this at the beginning.
- **Assignee**: All created issues and core repository PRs must be assigned to the user (`--assignee "@me"` or `manuelbuil`).

---

## CRUCIAL MANDATES: NO AUTOMATIC MERGING & GIT IDENTITY
- **NEVER AUTOMERGE PRs:** Under no circumstances should this skill or any agent attempt to automatically merge any created Pull Requests (on K3s, RKE2, `k3s-charts`, or `rke2-charts`). Your scope is strictly limited to creating the issues and Pull Requests.
- **MANUAL REVIEW ONLY:** All PRs must remain open to be reviewed, approved, and manually merged by human maintainers.
- **PAUSE AND WAIT FOR MERGE:** Whenever a step states "wait for merge", you must pause execution, present the PR URL to the user, and wait for confirmation that the PR has been merged before proceeding to downstream steps. Do not execute `gh pr merge`.
- **GIT IDENTITY CONFIGURATION:** Before making any commits, verify or configure the local Git author identity and email (e.g., `git config user.name "Manuel Buil"` and `git config user.email "mbuil@suse.com"`) so that commits and `Signed-off-by` trailers have correct authorship. Always use `git commit -s`.

---

## TOOLING & GITHUB INTERACTION
- **GitHub MCP Server Preferred:** When creating issues, pull requests, or updating metadata, prefer using the **GitHub MCP Server** tools (`mcp_github_issue_write`, `mcp_github_create_pull_request`, `mcp_github_pull_request_read`, etc.) if available in the session.
- **`gh` CLI Fallback:** If GitHub MCP tools are unavailable or unconfigured, fall back to executing the corresponding GitHub CLI (`gh`) commands via shell commands.
- **Local Workflows via Shell:** All local Git operations (branching, staged commits with `-s`, pushing) and chart build commands (`make prepare`, `make patch`, `make charts`, `make validate`, and Python helper execution) must be performed directly in the repository directory via shell execution.

---

## Bundled Helper Script
This skill bundles a pre-written, deterministic Python script at `scripts/update_crds.py` (located in this skill's directory) to handle downloading upstream CRD bundles, adding the `helm.sh/resource-policy: keep` annotation, separating experimental CRDs, and updating safe-upgrades policies.

> **CRITICAL MANDATE: DO NOT REWRITE OR RE-IMPLEMENT THIS SCRIPT FROM SCRATCH.**
> Always run the pre-existing script using its path (refer to `<available_resources>` or the skill directory):

```bash
# For K3s:
python3 <skill-dir>/scripts/update_crds.py --version $GATEWAY_API_VERSION --charts-dir <path-to-k3s-charts> --target <gateway-api-crd|traefik-1.34-1.36>

# For RKE2:
python3 <skill-dir>/scripts/update_crds.py --version $GATEWAY_API_VERSION --charts-dir <path-to-rke2-charts> --target <rke2-gateway-api-crd|rke2-traefik-1.34-1.36>
```

---

## 1. K3s Automation Flow

Perform the following steps sequentially for K3s:

### Step 1.1: Create Master Issue (K3s)
Ask the user for the target **Milestone** (e.g., `2026-10 Release Cycle`).
Create an issue on `k3s-io/k3s` requesting a Gateway API bump, assigned to the user (`@me` or `manuelbuil`).
- **Title**: `Bump gateway-api to $GATEWAY_API_SEMVER`
- **Body**:
  ```markdown
  K3s is bundling <PREVIOUS_VERSION> but there is a new version available.

  **Describe the solution you'd like**
  Bump to the new gateway-api version: $GATEWAY_API_VERSION
  ```
- **CLI Command**:
  ```bash
  gh issue create --repo k3s-io/k3s \
    --title "Bump gateway-api to $GATEWAY_API_SEMVER" \
    --assignee "@me" \
    --milestone "$MILESTONE" \
    --body "K3s is bundling <PREVIOUS_VERSION> but there is a new version available.

  **Describe the solution you'd like**
  Bump to the new gateway-api version: $GATEWAY_API_VERSION"
  ```
*(Retrieve and note the created master issue number, e.g., `#14766`)*

---

### Step 1.2: Create Consolidated PR on `k3s-charts`

This step updates both the standalone modern chart (`packages/gateway-api-crd`) and the legacy Traefik package (`packages/traefik-1.34-1.36`) in a single PR targeting `main`. This avoids merge conflicts on `index.yaml` and reduces PR review overhead.

1. Navigate to the `k3s-charts` repository.
2. Checkout `main` and pull the latest changes:
   ```bash
   git checkout main && git pull
   git checkout -b bump-gateway-api-$GATEWAY_API_SEMVER
   ```

#### Part A: Update Modern Chart (`packages/gateway-api-crd`)
3. Update CRD definitions, chart metadata, and policies:
   - **Automated option (recommended)**:
     ```bash
     python3 <skill-dir>/scripts/update_crds.py --version $GATEWAY_API_VERSION --k3s-charts . --target gateway-api-crd
     ```
   - **Manual option**:
     - In `packages/gateway-api-crd/charts/Chart.yaml`, set `appVersion: $GATEWAY_API_VERSION` and `version: $GATEWAY_API_SEMVER`.
     - In `packages/gateway-api-crd/package.yaml`, set `packageVersion: 1` (or increment if re-packaging the same version).
     - Download upstream `standard-install.yaml` from `https://github.com/kubernetes-sigs/gateway-api/releases/download/$GATEWAY_API_VERSION/standard-install.yaml`.
     - Separate each CRD document into `packages/gateway-api-crd/charts/crdfiles/<filename>.yaml` and add `helm.sh/resource-policy: keep` under `metadata.annotations`.
     - Download upstream `experimental-install.yaml` and extract only experimental CRDs (not present in standard) into `packages/gateway-api-crd/charts/experimentalcrds/<filename>.yaml` (do not add keep annotations here).
     - Update `packages/gateway-api-crd/charts/templates/safe-upgrades.yaml` with the `ValidatingAdmissionPolicy` and `ValidatingAdmissionPolicyBinding` from `standard-install.yaml`.
4. Build modern chart assets:
   ```bash
   PACKAGE=gateway-api-crd make charts
   ```
   *(This generates `assets/gateway-api-crd/gateway-api-crd-${GATEWAY_API_SEMVER}01.tgz`, `charts/gateway-api-crd/${GATEWAY_API_SEMVER}01/`, and updates `index.yaml`)*
5. Stage and commit Part A:
   ```bash
   git add packages/gateway-api-crd charts/gateway-api-crd assets/gateway-api-crd index.yaml
   git commit -s -m "Bump gateway-api-crd to $GATEWAY_API_VERSION"
   ```

#### Part B: Update Legacy Traefik Package (`packages/traefik-1.34-1.36`)
6. Prepare the package working directory:
   ```bash
   PACKAGE=traefik-1.34-1.36 make prepare
   ```
7. Update the standard Gateway API CRD bundle in Traefik:
   - **Automated option (recommended)**:
     ```bash
     python3 <skill-dir>/scripts/update_crds.py --version $GATEWAY_API_VERSION --k3s-charts . --target traefik-1.34-1.36
     ```
   - **Manual option**:
     - Increment `packageVersion` in `packages/traefik-1.34-1.36/package.yaml`.
     - Download upstream `standard-install.yaml`.
     - Ensure each CRD document has `helm.sh/resource-policy: keep` in `metadata.annotations`.
     - Overwrite `packages/traefik-1.34-1.36/charts-crd/templates/gateway-standard-install.yaml` with the concatenated standard CRDs.
8. Generate patches, charts, and clean up:
   ```bash
   PACKAGE=traefik-1.34-1.36 make patch
   PACKAGE=traefik-1.34-1.36 make charts
   PACKAGE=traefik-1.34-1.36 make clean
   ```
9. Stage and commit Part B:
   ```bash
   git add packages/traefik-1.34-1.36 charts/ assets/ index.yaml
   git commit -s -m "Bump Gateway-API to $GATEWAY_API_VERSION in traefik-1.34-1.36"
   ```

#### Part C: Validate and Submit PR
10. Validate all charts:
    ```bash
    make validate
    ```
11. Push and create a single Pull Request on `k3s-io/k3s-charts` (targeting `main`):
    - **Title**: `Bump gateway-api to $GATEWAY_API_VERSION`
    - **CLI Command**:
      ```bash
      git push origin bump-gateway-api-$GATEWAY_API_SEMVER
      gh pr create --repo k3s-io/k3s-charts \
        --title "Bump gateway-api to $GATEWAY_API_VERSION" \
        --body "**Proposed Changes**
      - Bump gateway-api-crd to $GATEWAY_API_VERSION (for K3s master and 1.37)
      - Bump gateway-api to $GATEWAY_API_VERSION in traefik-1.34-1.36 (for K3s 1.34-1.36)

      **Types of Changes**
      Version bump

      **Verification**
      - Verify standalone gateway-api-crd chart has 10 standard CRDs on $GATEWAY_API_VERSION with keep annotation.
      - Verify traefik-crd contains updated gateway-api CRDs on $GATEWAY_API_VERSION with keep annotation.

      **Linked Issues**
      https://github.com/k3s-io/k3s/issues/<MASTER_ISSUE_NUMBER>

      **User-Facing Change**
      ```release-note
      Bump gateway-api to $GATEWAY_API_VERSION
      ```"
      ```
    *(Note: Replace `<MASTER_ISSUE_NUMBER>` with the issue number obtained in Step 1.1, e.g., `https://github.com/k3s-io/k3s/issues/14766`)*
12. **PAUSE & WAIT FOR MERGE:** Present the PR link to the user and wait until it is merged.
    *(Retrieve and note both chart versions:*
    - `$GATEWAY_CHART_VERSION` from `assets/gateway-api-crd/`, e.g., `1.6.301`
    - `$TRAEFIK_CRD_CHART_VERSION` from `assets/traefik-crd/`, e.g., `40.1.7+up40.1.0`*)*

---

### Step 1.3: Update K3s Core Repository (`k3s-io/k3s`) - Main

Once the consolidated PR is merged on `k3s-charts`, update `k3s-io/k3s`:

1. Navigate to the `k3s` repository.
2. Checkout `main` and pull latest changes:
   ```bash
   git checkout main && git pull
   git checkout -b bump-gateway-api-$GATEWAY_API_SEMVER
   ```
3. Update `manifests/gateway-api-crd.yaml`:
   Update the chart URL to point to the new chart version:
   ```yaml
   chart: https://%{KUBERNETES_API}%/static/charts/gateway-api-crd-$GATEWAY_CHART_VERSION.tgz
   ```
4. Commit:
   ```bash
   git add manifests/gateway-api-crd.yaml
   git commit -s -m "Bump gateway-api to $GATEWAY_API_SEMVER"
   ```
5. Push and create Pull Request on `k3s-io/k3s` targeting `main`:
   ```bash
   git push origin bump-gateway-api-$GATEWAY_API_SEMVER
   gh pr create --repo k3s-io/k3s \
     --base main \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --title "Bump gateway-api to $GATEWAY_API_SEMVER" \
     --body "#### Proposed Changes
   Bump gateway-api to $GATEWAY_API_SEMVER

   #### Types of Changes
   Version bump

   #### Verification
   There are 10 Gateway API CRDs, all on $GATEWAY_API_VERSION with helm.sh/resource-policy: keep annotation.

   #### Linked Issues
   Resolves #<MASTER_ISSUE_NUMBER>

   #### User-Facing Change
   \`\`\`release-note
   Bump gateway-api to $GATEWAY_API_SEMVER
   \`\`\`"
   ```
6. **PAUSE & WAIT FOR MERGE:** Present the PR link to the user and note the merged PR number (`#<K3S_MASTER_PR_NUMBER>`).

---

### Step 1.4: Create Backports for K3s

Ask the user which release branches require backports (typically `release-1.37`, `release-1.36`, `release-1.35`, and `release-1.34`).

> **CRITICAL ARCHITECTURAL DISTINCTION FOR BACKPORTS:**
> - **Release-1.37:** Bundles standalone Gateway API CRDs in `manifests/gateway-api-crd.yaml`. This can be cherry-picked from `main` or updated directly.
> - **Release-1.36, Release-1.35, Release-1.34:** `manifests/gateway-api-crd.yaml` **DOES NOT EXIST** on these branches! **DO NOT attempt to cherry-pick commits from `main`**. Gateway API CRDs are bundled inside Traefik for these versions, so backporting requires modifying `manifests/traefik.yaml` to update both `traefik-crd` and `traefik` charts to `$TRAEFIK_CRD_CHART_VERSION`.

#### A. Release-1.37 Backport (Standalone `gateway-api-crd` chart):
1. Create Backport Issue:
   ```bash
   gh issue create --repo k3s-io/k3s \
     --title "[Release-1.37] Bump gateway-api to $GATEWAY_API_SEMVER" \
     --label "kind/backport" \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --body "Backport fix for Bump gateway-api to $GATEWAY_API_SEMVER

   * #<MASTER_ISSUE_NUMBER>"
   ```
   *(Note the created backport issue number)*
2. In `k3s` repo:
   ```bash
   git checkout release-1.37 && git pull
   git checkout -b issue-<BACKPORT_ISSUE_NUMBER>_release-1.37
   ```
3. Update `manifests/gateway-api-crd.yaml` with the new chart version `$GATEWAY_CHART_VERSION`.
4. Commit and push:
   ```bash
   git add manifests/gateway-api-crd.yaml
   git commit -s -m "Bump gateway-api to $GATEWAY_API_SEMVER"
   git push origin issue-<BACKPORT_ISSUE_NUMBER>_release-1.37
   ```
5. Create Pull Request targeting `release-1.37`:
   ```bash
   gh pr create --repo k3s-io/k3s \
     --base release-1.37 \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --title "[Release-1.37] Bump gateway-api to $GATEWAY_API_SEMVER" \
     --body "Issue: https://github.com/k3s-io/k3s/issues/<BACKPORT_ISSUE_NUMBER>
Backport: https://github.com/k3s-io/k3s/pull/<MASTER_PR_NUMBER>"
   ```

#### B. Legacy Backports (`release-1.36`, `release-1.35`, `release-1.34` - Traefik CRD):
For each legacy branch `$branch`:
1. Create Backport Issue:
   ```bash
   gh issue create --repo k3s-io/k3s \
     --title "[Release-$branch] Bump gateway-api to $GATEWAY_API_SEMVER" \
     --label "kind/backport" \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --body "Backport fix for Bump gateway-api to $GATEWAY_API_SEMVER

   * #<MASTER_ISSUE_NUMBER>"
   ```
   *(Note `<BACKPORT_ISSUE_NUMBER>`)*
2. In `k3s` repo:
   ```bash
   git checkout release-$branch && git pull
   git checkout -b issue-<BACKPORT_ISSUE_NUMBER>_release-$branch
   ```
3. Update `manifests/traefik.yaml`:
   Update both the `traefik-crd` and `traefik` chart URLs to point to `$TRAEFIK_CRD_CHART_VERSION`:
   ```yaml
   chart: https://%{KUBERNETES_API}%/static/charts/traefik-crd-$TRAEFIK_CRD_CHART_VERSION.tgz
   ```
   and
   ```yaml
   chart: https://%{KUBERNETES_API}%/static/charts/traefik-$TRAEFIK_CRD_CHART_VERSION.tgz
   ```
4. Commit and push:
   ```bash
   git add manifests/traefik.yaml
   git commit -s -m "Bump gateway-api to $GATEWAY_API_SEMVER"
   git push origin issue-<BACKPORT_ISSUE_NUMBER>_release-$branch
   ```
5. Create Pull Request targeting `release-$branch`:
   ```bash
   gh pr create --repo k3s-io/k3s \
     --base release-$branch \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --title "[Release-$branch] Bump gateway-api to $GATEWAY_API_SEMVER" \
     --body "Issue: https://github.com/k3s-io/k3s/issues/<BACKPORT_ISSUE_NUMBER>
Backport: https://github.com/k3s-io/k3s/pull/<MASTER_PR_NUMBER>"
   ```

---

## 2. RKE2 Automation Flow

Perform the following steps sequentially for RKE2:

### Step 2.1: Create Master Issue (RKE2)
Ask the user for the target **Milestone** (e.g., `2026-10 Release Cycle`) if not already obtained.
Create an issue on `rancher/rke2` requesting a Gateway API bump, assigned to the user (`@me` or `manuelbuil`).
- **Title**: `Bump gateway-api to $GATEWAY_API_SEMVER`
- **Body**:
  ```markdown
  RKE2 is bundling <PREVIOUS_VERSION> but there is a new version available.

  **Describe the solution you'd like**
  Bump to the new gateway-api version: $GATEWAY_API_VERSION
  ```
- **CLI Command**:
  ```bash
  gh issue create --repo rancher/rke2 \
    --title "Bump gateway-api to $GATEWAY_API_SEMVER" \
    --assignee "@me" \
    --milestone "$MILESTONE" \
    --body "RKE2 is bundling <PREVIOUS_VERSION> but there is a new version available.

  **Describe the solution you'd like**
  Bump to the new gateway-api version: $GATEWAY_API_VERSION"
  ```
*(Retrieve and note the created master issue number, e.g., `#11353`)*

---

### Step 2.2: Create Consolidated PR on `rke2-charts` (targeting `main-source`)

In `rke2-charts`, development happens strictly on the **`main-source`** branch.
**Important difference from `k3s-charts`:** `assets/`, `charts/`, and `index.yaml` are NOT committed on `main-source`. Only the `packages/` directory changes are committed.

1. Navigate to the `rke2-charts` repository.
2. Checkout `main-source` and pull latest changes:
   ```bash
   git checkout main-source && git pull
   git checkout -b bump-gateway-api-$GATEWAY_API_SEMVER
   ```

#### Part A: Update Modern Chart (`packages/rke2-gateway-api-crd`)
3. Update CRD definitions, chart metadata, and policies:
   - **Automated option (recommended)**:
     ```bash
     python3 <skill-dir>/scripts/update_crds.py --version $GATEWAY_API_VERSION --charts-dir . --target rke2-gateway-api-crd
     ```
   - **Manual option**:
     - In `packages/rke2-gateway-api-crd/charts/Chart.yaml`, set `appVersion: $GATEWAY_API_VERSION` and `version: $GATEWAY_API_SEMVER`.
     - In `packages/rke2-gateway-api-crd/package.yaml`, ensure `packageVersion: 00` (or increment if re-packaging the same version).
     - Download upstream `standard-install.yaml` and separate into `packages/rke2-gateway-api-crd/charts/crdfiles/<filename>.yaml` with `helm.sh/resource-policy: keep` under `metadata.annotations`.
     - Download upstream `experimental-install.yaml` and extract experimental-only CRDs into `packages/rke2-gateway-api-crd/charts/experimentalcrds/<filename>.yaml`.
     - Update `packages/rke2-gateway-api-crd/charts/templates/safe-upgrades.yaml` with the upstream `ValidatingAdmissionPolicy` and `ValidatingAdmissionPolicyBinding`.
4. Stage and commit Part A:
   ```bash
   git add packages/rke2-gateway-api-crd
   git commit -s -m "Bump gateway-api-crd to $GATEWAY_API_VERSION"
   ```

#### Part B: Update Legacy Traefik Package (`packages/rke2-traefik-1.34-1.36`)
5. Prepare the package working directory:
   ```bash
   PACKAGE=rke2-traefik-1.34-1.36 make prepare
   ```
6. Update standard Gateway API CRD bundle in Traefik:
   - **Automated option (recommended)**:
     ```bash
     python3 <skill-dir>/scripts/update_crds.py --version $GATEWAY_API_VERSION --charts-dir . --target rke2-traefik-1.34-1.36
     ```
   - **Manual option**:
     - Increment `packageVersion` in `packages/rke2-traefik-1.34-1.36/package.yaml` (e.g. `14` -> `15`).
     - Overwrite `packages/rke2-traefik-1.34-1.36/charts-crd/templates/gateway-standard-install.yaml` with upstream `standard-install.yaml` including the `helm.sh/resource-policy: keep` annotation on each CRD.
7. Generate patch and clean up:
   ```bash
   PACKAGE=rke2-traefik-1.34-1.36 make patch
   PACKAGE=rke2-traefik-1.34-1.36 make clean
   ```
8. Stage and commit Part B:
   ```bash
   git add packages/rke2-traefik-1.34-1.36
   git commit -s -m "Bump Gateway-API to $GATEWAY_API_VERSION in rke2-traefik-1.34-1.36"
   ```

#### Part C: Submit PR on `main-source`
9. Push branch and create Pull Request on `rancher/rke2-charts`:
   - **Base Branch:** `main-source`
   - **Title:** `Bump gateway-api to $GATEWAY_API_VERSION`
   - **CLI Command**:
     ```bash
     git push origin bump-gateway-api-$GATEWAY_API_SEMVER
     gh pr create --repo rancher/rke2-charts \
       --base main-source \
       --title "Bump gateway-api to $GATEWAY_API_VERSION" \
       --body "**Proposed Changes**
     - Bump rke2-gateway-api-crd to $GATEWAY_API_VERSION (for RKE2 master and 1.37)
     - Bump gateway-api to $GATEWAY_API_VERSION in rke2-traefik-1.34-1.36 (for RKE2 1.34-1.36)

     **Types of Changes**
     Version bump

     **Verification**
     - Verify standalone rke2-gateway-api-crd chart has 10 standard CRDs on $GATEWAY_API_VERSION with keep annotation.
     - Verify rke2-traefik-1.34-1.36 contains updated gateway-api CRDs on $GATEWAY_API_VERSION with keep annotation.

     **Linked Issues**
     https://github.com/rancher/rke2/issues/<RKE2_MASTER_ISSUE_NUMBER>

     **User-Facing Change**
     ```release-note
     Bump gateway-api to $GATEWAY_API_VERSION
     ```"
     ```
10. **PAUSE & WAIT FOR MERGE:** Present the PR link to the user and wait until it is merged.
    *(Note the chart version numbers:*
    - `$RKE2_GATEWAY_CHART_VERSION`: `${GATEWAY_API_SEMVER}00` (e.g., `1.6.300`)
    - `$RKE2_TRAEFIK_CHART_VERSION`: e.g., `40.1.015` (from `packages/rke2-traefik-1.34-1.36/package.yaml`)*)*

---

### Step 2.3: Update RKE2 Core Repository (`rancher/rke2`) - Master

In RKE2, all bundled charts are tracked in **`charts/chart_versions.yaml`**.

1. Navigate to the `rke2` repository.
2. Checkout `master` and pull latest changes:
   ```bash
   git checkout master && git pull
   git checkout -b bump-gateway-api-$GATEWAY_API_SEMVER
   ```
3. Update `charts/chart_versions.yaml`:
   Locate the `rke2-gateway-api-crd` entry and update `version` to `$RKE2_GATEWAY_CHART_VERSION`:
   ```yaml
     - version: $RKE2_GATEWAY_CHART_VERSION
       filename: /charts/rke2-gateway-api-crd.yaml
       bootstrap: false
       package: rke2-gateway-api-crd
       takeOwnership: true
   ```
4. Commit:
   ```bash
   git add charts/chart_versions.yaml
   git commit -s -m "Bump gateway API to $GATEWAY_API_SEMVER"
   ```
5. Push and create Pull Request on `rancher/rke2` targeting `master`:
   ```bash
   git push origin bump-gateway-api-$GATEWAY_API_SEMVER
   gh pr create --repo rancher/rke2 \
     --base master \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --title "Bump gateway API to $GATEWAY_API_SEMVER" \
     --body "#### Proposed Changes
   Bump gateway API to $GATEWAY_API_SEMVER

   #### Types of Changes
   Version bump

   #### Verification
   Deploy RKE2 and check that there are 10 Gateway API CRDs on $GATEWAY_API_VERSION with helm.sh/resource-policy: keep annotation.

   #### Linked Issues
   Resolves #<RKE2_MASTER_ISSUE_NUMBER>

   #### User-Facing Change
   \`\`\`release-note
   Bump gateway-api to $GATEWAY_API_SEMVER
   \`\`\`"
   ```
6. **PAUSE & WAIT FOR MERGE:** Present the PR link to the user and note the merged PR number (`#<RKE2_MASTER_PR_NUMBER>`).

---

### Step 2.4: Create Backports for RKE2

Ask the user which release branches require backports (typically `release-1.37`, `release-1.36`, `release-1.35`, and `release-1.34`).

> **CRITICAL ARCHITECTURAL DISTINCTION FOR RKE2 BACKPORTS:**
> - **Release-1.37:** Updates `rke2-gateway-api-crd` in `charts/chart_versions.yaml` to `$RKE2_GATEWAY_CHART_VERSION`.
> - **Release-1.36, Release-1.35, Release-1.34:** `rke2-gateway-api-crd` **DOES NOT EXIST** in `charts/chart_versions.yaml` on these branches! Instead, update **both** `rke2-traefik` and `rke2-traefik-crd` entries in `charts/chart_versions.yaml` to `$RKE2_TRAEFIK_CHART_VERSION` (e.g., `40.1.015`).

#### A. Release-1.37 Backport (Standalone `rke2-gateway-api-crd` chart):
1. Create Backport Issue:
   ```bash
   gh issue create --repo rancher/rke2 \
     --title "[Release 1.37] Bump gateway API to $GATEWAY_API_SEMVER" \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --body "Backport: https://github.com/rancher/rke2/issues/<RKE2_MASTER_ISSUE_NUMBER>"
   ```
   *(Note `<RKE2_BACKPORT_ISSUE_NUMBER>`)*
2. In `rke2` repo:
   ```bash
   git checkout release-1.37 && git pull
   git checkout -b issue-<RKE2_BACKPORT_ISSUE_NUMBER>_release-1.37
   ```
3. Update `charts/chart_versions.yaml`:
   Update `version` under `package: rke2-gateway-api-crd` to `$RKE2_GATEWAY_CHART_VERSION`.
4. Commit and push:
   ```bash
   git add charts/chart_versions.yaml
   git commit -s -m "Bump gateway API to $GATEWAY_API_SEMVER"
   git push origin issue-<RKE2_BACKPORT_ISSUE_NUMBER>_release-1.37
   ```
5. Create Pull Request targeting `release-1.37`:
   ```bash
   gh pr create --repo rancher/rke2 \
     --base release-1.37 \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --title "[Release 1.37] Bump gateway API to $GATEWAY_API_SEMVER" \
     --body "Issue: https://github.com/rancher/rke2/issues/<RKE2_BACKPORT_ISSUE_NUMBER>
Backport: https://github.com/rancher/rke2/pull/<RKE2_MASTER_PR_NUMBER>"
   ```

#### B. Legacy Backports (`release-1.36`, `release-1.35`, `release-1.34` - Traefik package):
For each legacy branch `$branch`:
1. Create Backport Issue:
   ```bash
   gh issue create --repo rancher/rke2 \
     --title "[Release $branch] Bump gateway API to $GATEWAY_API_SEMVER" \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --body "Backport: https://github.com/rancher/rke2/issues/<RKE2_MASTER_ISSUE_NUMBER>"
   ```
   *(Note `<RKE2_BACKPORT_ISSUE_NUMBER>`)*
2. In `rke2` repo:
   ```bash
   git checkout release-$branch && git pull
   git checkout -b issue-<RKE2_BACKPORT_ISSUE_NUMBER>_release-$branch
   ```
3. Update `charts/chart_versions.yaml`:
   Update `version` for both `rke2-traefik` and `rke2-traefik-crd` entries (under `package: rke2-traefik-1.34-1.36`) to `$RKE2_TRAEFIK_CHART_VERSION` (e.g., `40.1.015`).
4. Commit and push:
   ```bash
   git add charts/chart_versions.yaml
   git commit -s -m "Bump gateway-api to $GATEWAY_API_SEMVER"
   git push origin issue-<RKE2_BACKPORT_ISSUE_NUMBER>_release-$branch
   ```
5. Create Pull Request targeting `release-$branch`:
   ```bash
   gh pr create --repo rancher/rke2 \
     --base release-$branch \
     --assignee "@me" \
     --milestone "$MILESTONE" \
     --title "[Release $branch] Bump gateway API to $GATEWAY_API_SEMVER" \
     --body "Issue: https://github.com/rancher/rke2/issues/<RKE2_BACKPORT_ISSUE_NUMBER>
Backport: https://github.com/rancher/rke2/pull/<RKE2_MASTER_PR_NUMBER>"
   ```
