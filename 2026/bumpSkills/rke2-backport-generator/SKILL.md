---
name: rke2-backport-generator
description: Generates the full matrix of backport tracking issues and Pull Requests for RKE2 across maintained release branches (1.37, 1.36, 1.35) following a master PR. Uses rke2-constants for default configuration.
---

# RKE2 Backport Generator Skill

This atomic skill automates the creation of backport tracking issues and Pull Requests across all maintained RKE2 release branches in `rancher/rke2`. Configuration values (branches, milestones, author identity) are provided by **`rke2-constants`**.

---

## 1. Core Mandates

1. **NEVER AUTOMERGE PRS**: All PRs must remain open for human review and merge.
2. **GIT IDENTITY & DCO**: Always commit with proper git identity (`rke2-constants`: `Manuel Buil <mbuil@suse.com>`) and `-s` sign-off.
3. **NO FORCE PUSHING**: `git push --force` or `git push -f` is strictly forbidden.
4. **SSH FOR GIT REMOTES**: Use `GIT_SSH_COMMAND=ssh` for remote pushes to `rke2-constants:RKE2_REMOTE`.
5. **METADATA STANDARDS**:
   - **Milestone**: Active release cycle milestone from `rke2-constants` (e.g., `2026-12 Release Cycle` -> `373`).
   - **Assignee**: `rke2-constants:DEFAULT_ASSIGNEE` (`manuelbuil`).
   - **Labels**: Backport issues **MUST** have the `kind/backport` label.
   - **Backport Issue Body**: Must link exclusively to the master tracking issue:
     ```markdown
     Backport: https://github.com/rancher/rke2/issues/<MASTER_ISSUE_NUMBER>
     ```
   - **Backport PR Body**: Must link both the backport issue and the master PR:
     ```markdown
     Issue: https://github.com/rancher/rke2/issues/<BACKPORT_ISSUE_NUMBER>
     Backport: https://github.com/rancher/rke2/pull/<MASTER_PR_NUMBER>
     ```

---

## 2. Inputs

- **`COMPONENT`**: Name of the component (e.g., `rke2-traefik`, `rke2-cilium`, `rke2-coredns`, `rke2-snapshot-controller`, `rancher-vsphere-cpi`).
- **`MASTER_ISSUE_NUMBER`**: GitHub issue number of the master tracking issue.
- **`MASTER_PR_NUMBER`**: GitHub PR number of the master pull request.
- **`IMAGE_TAG`**: The target container image tag (or branch-specific tags).
- **`CHART_VERSION`**: The target chart version (or branch-specific versions).
- **`TARGET_BRANCHES`** *(Defaults to active branches in `rke2-constants`: `release-1.37`, `release-1.36`, `release-1.35`)*.

---

## 3. Execution per Release Branch

Execute the following cycle sequentially for **EACH** target branch in `$TARGET_BRANCHES`:

### Step 1: Create Backport Tracking Issue
- **Repository**: `rancher/rke2`
- **Title**: `[Release-$branch] Bump <COMPONENT> to <CHART_VERSION/TAG>`
- **Assignee**: From `rke2-constants` (`manuelbuil`)
- **Milestone**: Active release milestone ID from `rke2-constants`
- **Labels**: `["kind/backport"]`
- **Body**:
  ```markdown
  Backport: https://github.com/rancher/rke2/issues/<MASTER_ISSUE_NUMBER>
  ```
- Store the returned issue number as `$BACKPORT_ISSUE_NUMBER`.

### Step 2: Checkout & Prepare Branch
```bash
cd /path/to/rke2
GIT_SSH_COMMAND=ssh git fetch upstream release-$branch
git checkout -b bump-<component>-$branch upstream/release-$branch
```

### Step 3: Apply Code Changes
1. **`charts/chart_versions.yaml`**:
   - Update chart version to the target version for that branch.
   - For components with branch-specific chart streams (consult `rke2-constants` cheat sheet, e.g., Traefik), ensure the branch uses its corresponding chart version (e.g., `42.x` on 1.37 vs. `40.x` on 1.35-1.36).
2. **`scripts/build-images`**:
   - Update the container image tag to `$IMAGE_TAG`.
   - **Scoped Replacements**: Ensure edits are strictly scoped within the target image block (consult `rke2-constants` cheat sheet, e.g., `images-cilium.txt`), avoiding unintended global replacements of shared images (like `hardened-cni-plugins`).
   - **File Permissions**: Keep `scripts/build-images` in `100755` executable mode.
3. **`scripts/version.sh`** *(if script-based component)*:
   - Update the hardcoded version variable directly.

### Step 4: Mandatory Validation
Always execute:
```bash
bash scripts/validate-charts
```
- Verifies that all charts in `charts/chart_versions.yaml` download via HTTP 200 from `rke2-charts.rancher.io`.
- Verifies that all images required by the chart exist in `scripts/build-images`.
- **Halt on error**: Do not commit if `validate-charts` reports errors or missing images. Fix the mismatch first.

### Step 5: Commit, Push & Open Backport PR
```bash
git commit -a -s -m "[Release-$branch] Bump <COMPONENT> to <CHART_VERSION/TAG>"
GIT_SSH_COMMAND=ssh git push git@github.com:rancher/rke2.git bump-<component>-$branch
```

- Create Pull Request on `rancher/rke2`:
  - **Base**: `release-$branch`
  - **Head**: `bump-<component>-$branch`
  - **Title**: `[Release-$branch] Bump <COMPONENT> to <CHART_VERSION/TAG>`
  - **Body**:
    ```markdown
    Issue: https://github.com/rancher/rke2/issues/<BACKPORT_ISSUE_NUMBER>
    Backport: https://github.com/rancher/rke2/pull/<MASTER_PR_NUMBER>
    ```

---

## 4. Summary Matrix Output

Once all branches have been processed, present the user with a clean summary table:

| Branch | Issue | Pull Request | Chart Version | Image Tag |
| :--- | :--- | :--- | :--- | :--- |
| **`release-1.37`** | #... | #... | ... | ... |
| **`release-1.36`** | #... | #... | ... | ... |
| **`release-1.35`** | #... | #... | ... | ... |
