# Security Responder Component Bump Recipe

## 1. Overview
- **Component**: RKE2 Security Responder
- **Upstream Repository**: `rancher/rke2-security-responder`
- **RKE2 Manifest**: `/charts/rke2-security-responder.yaml` (`bootstrap: false`)
- **Airgap Block in `scripts/build-images`**: `images-core.txt`
- **Primary Image**: `${REGISTRY}/rancher/rke2-security-responder:v<VERSION>` (e.g., `v0.1.10`)
- **CRITICAL BRANCH RESTRICTION**:
  - Supported starting in **`1.37` (`release-1.37`)** and newer.
  - **NEVER create backport issues or PRs for branches lower than `1.37`** (such as `1.36`, `1.35`).

---

## 2. Optional Pre-Step: Upstream Release (`rancher/rke2-security-responder`)

If bumping Go or cutting a new release in `rke2-security-responder`:
1. Bump Go directive in `go.mod`, `.github/workflows/ci.yml`, and `Dockerfile` (`FROM rancher/hardened-build-base:v${GO_VERSION}b1`).
2. Increment patch version in `charts/rke2-security-responder/Chart.yaml` (`version` and `appVersion`) and `values.yaml` (`tag: v<VERSION>`).
3. Verify invariants: `./scripts/check-chart-version.sh`.
4. Commit with `-s`, open PR to `main`, wait for human merge.
5. Create tag/release `v<VERSION>` on `rancher/rke2-security-responder`. This triggers the multi-arch release workflow.

---

## 3. RKE2-Charts Workflow (`rancher/rke2-charts`)
- **Package**: `packages/rke2-security-responder`
- **Target File**: `packages/rke2-security-responder/package.yaml`
  - Update `commit:` to the latest commit SHA from the `main` branch of `rancher/rke2-security-responder`.
  - Maintain `packageVersion: 01` (or increment if bumping commit without an upstream version increment).
  ```yaml
  url: https://github.com/rancher/rke2-security-responder.git
  subdirectory: charts/rke2-security-responder
  commit: <COMMIT_SHA>
  packageVersion: 01
  ```
- Commit with `-s`, push, and open PR targeting `main-source`.
- **PAUSE FOR HUMAN MERGE & CI ASSETS RELEASE**.

---

## 4. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/rke2-security-responder.yaml` (format: `<version><packageVersion>`, e.g., `0.1.1001`).
- `bootstrap: false` is standard for Security Responder.

### Airgap Image Update (`scripts/build-images`):
- Inside `images-core.txt`, update `${REGISTRY}/rancher/rke2-security-responder:v<OLD_VERSION>` to `${REGISTRY}/rancher/rke2-security-responder:v<NEW_VERSION>`.
- **CRITICAL FILE PERMISSIONS**: Ensure `scripts/build-images` maintains `755` (`100755 executable`) permissions so no unwanted file mode change is introduced into git diffs.

### Backport Rules:
- **`master`**: Always updated.
- **`release-1.37`**: Valid backport target.
- **`release-1.36` & `release-1.35`**: **DO NOT BACKPORT**. Component does not exist on these branches.
