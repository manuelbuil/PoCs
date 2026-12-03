# Canal Component Bump Recipe

## 1. Overview
- **Component**: Canal CNI (Flannel networking + Calico network policy)
- **RKE2 Manifest**: `/charts/rke2-canal.yaml` (`bootstrap: true`)
- **Airgap Block in `scripts/build-images`**: `images-canal.txt`
- **Primary Images**:
  - `${REGISTRY}/rancher/hardened-cni-plugins:<TAG>`
  - `${REGISTRY}/rancher/hardened-calico:<TAG>`
  - `${REGISTRY}/rancher/hardened-flannel:<TAG>`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)
- **Package**: `packages/rke2-canal`
- **Chart Origin**: `url: local`
- **Target Files**:
  - **`package.yaml`**:
    - Increment `packageVersion` by 1 (e.g., `05` -> `06`).
  - **`charts/Chart.yaml`**:
    - Update `version:` to match the target Calico/Flannel build tag (e.g., `v3.33.1-build20261125`).
  - **`charts/values.yaml`**:
    - Under `calico`:
      - `cniPlugins.tag`: Update if `hardened-cni-plugins` is bumped.
      - `cniImage.tag`, `nodeImage.tag`, `flexvolImage.tag`, `kubeControllerImage.tag`: Update to the new `hardened-calico` tag.
    - Under `flannel`:
      - `image.tag`: Update to the new `hardened-flannel` tag.

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/rke2-canal.yaml` (e.g., `3.33.108-build20261130`).
- `bootstrap: true` is standard for Canal.

### Airgap Image Block (`scripts/build-images`):
```bash
xargs -n1 -t $PULL_CMD_CORE << EOF > $BUILD_DIR/images-canal.txt
    ${REGISTRY}/rancher/hardened-cni-plugins:<TAG>
    ${REGISTRY}/rancher/hardened-calico:<TAG>
    ${REGISTRY}/rancher/hardened-flannel:<TAG>
EOF
```
- **CRITICAL**: Scope updates strictly inside the `images-canal.txt` block.
  - Do NOT globally replace `hardened-cni-plugins` or `hardened-flannel` across the entire `scripts/build-images` file, as release branches may intentionally keep older CNI plugin versions in other blocks (`images-flannel.txt`, `images-cilium.txt`, `images-multus.txt`).
  - Notice Canal uses `${REGISTRY}/rancher/hardened-calico:<TAG>` (unprefixed `hardened-calico`), distinct from standalone Calico which uses `hardened-calico-calico` in `images-calico.txt`.

### Active Release Branches:
- Canal is active across all maintained branches (`master`, `release-1.37`, `release-1.36`, `release-1.35`).
