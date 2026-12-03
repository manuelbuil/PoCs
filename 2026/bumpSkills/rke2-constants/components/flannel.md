# Flannel Component Bump Recipe

## 1. Overview
- **Component**: Flannel CNI Plugin
- **RKE2 Manifest**: `/charts/rke2-flannel.yaml`
- **Airgap Blocks in `scripts/build-images`**:
  - `images-flannel.txt`
  - `images-canal.txt`
- **Primary Images**:
  - `rancher/hardened-flannel:<TAG>`
  - `rancher/hardened-cni-plugins:<TAG>`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)
- **Package**: `packages/rke2-flannel`
- **Target Files**:
  - **`package.yaml`**:
    - If bumping image only: Increment `packageVersion` by 1.
    - If bumping upstream Flannel: Update `url:` to the new upstream archive (e.g., `https://github.com/flannel-io/flannel/releases/download/v0.28.11/flannel.tgz`) and set `packageVersion: 01`.
  - **`generated-changes/patch/values.yaml.patch`**:
    - Update `rancher/hardened-flannel` tag.
    - Update `rancher/hardened-cni-plugins` tag (if updated in tandem).
  - **Patches Regeneration** *(Only if upstream chart archive URL changed)*:
    ```bash
    env PACKAGE=rke2-flannel ./bin/charts-build-scripts prepare
    env PACKAGE=rke2-flannel ./bin/charts-build-scripts patch
    env PACKAGE=rke2-flannel ./bin/charts-build-scripts clean
    ```

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/rke2-flannel.yaml` (e.g., `0.28.1102`).
- `bootstrap: true` is standard for Flannel.

### Airgap Image Blocks (`scripts/build-images`):
- **CRITICAL**: `hardened-flannel` is included in **two** airgap text files:
  1. `images-flannel.txt`
  2. `images-canal.txt`
  Ensure `hardened-flannel:<TAG>` is updated in **both** blocks.
- If `hardened-cni-plugins` is also bumped:
  - Update inside `images-flannel.txt` and `images-canal.txt`.
  - Do NOT blindly replace `hardened-cni-plugins` across the entire file (e.g. `images-multus.txt`), as release branches may intentionally keep older CNI plugin versions for other network components.

### Windows Runtime (`Dockerfile.windows`) *(if upstream version changed)*:
- If Flannel or CNI plugin versions change upstream, verify if `Dockerfile.windows` requires matching updates for `FLANNEL_VERSION` and `CNI_PLUGIN_VERSION` along with sha256 checksums.
