# Multus Component Bump Recipe

## 1. Overview
- **Component**: Multus CNI (Multi-network CNI plugin)
- **RKE2 Manifests**:
  - `master` & `release-1.37`: `/charts/rke2-multus.yaml` and `/charts/rke2-multus-crd.yaml` (`bootstrap: false`, `package: rke2-multus-crd`, `takeOwnership: true`)
  - `release-1.36` & `release-1.35`: `/charts/rke2-multus.yaml` ONLY (`bootstrap: false`)
- **Airgap Block in `scripts/build-images`**: `images-multus.txt`
- **Primary Images**:
  - `${REGISTRY}/rancher/hardened-multus-cni:<TAG>` (e.g., `v4.3.2-build20261126`)
  - `${REGISTRY}/rancher/hardened-multus-thick:<TAG>` (e.g., `v4.3.2-build20261126`)
  - `${REGISTRY}/rancher/hardened-multus-dynamic-networks-controller:<TAG>` (e.g., `v0.3.9-build20261120`)
  - `${REGISTRY}/rancher/hardened-cni-plugins:<TAG>` (e.g., `v1.10.0-build20261126`)
  - `${REGISTRY}/rancher/hardened-whereabouts:<TAG>` (e.g., `v0.9.4-build20261127`)
  - `${REGISTRY}/rancher/mirrored-library-busybox:1.38.0`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)

Multus maintains **two parallel package directories** on `main-source`:
1. `packages/rke2-multus` (modern stream for `master` and `release-1.37`)
2. `packages/rke2-multus-1.34-1.36` (legacy stream for `release-1.36` and `release-1.35`)

### Stream Differences:
- **`packages/rke2-multus`**:
  - Uses `url: local`, `workingDir: charts`.
  - Has `additionalCharts` in `package.yaml` generating `rke2-multus-crd`.
  - Chart version in `charts/Chart.yaml` is standard semver (e.g., `v4.3.2`).
  - Depends on `packages/rke2-whereabouts`.
- **`packages/rke2-multus-1.34-1.36`**:
  - Uses `url: local`, `workingDir: charts`.
  - No `additionalCharts` (CRDs bundled in the main chart).
  - Chart version in `charts/Chart.yaml` has the build metadata suffix: `v4.3.2+v1.3436`.
  - Depends on `packages/rke2-whereabouts-1.34-1.36` (`version: 0.9.4+v1.3436`).

### Required Updates (Both Packages):
1. **`package.yaml`**:
   - Increment `packageVersion` by 1 in both packages.
2. **`charts/values.yaml`**:
   - `image.tag`: Update `hardened-multus-cni` tag.
   - `thickPlugin.image.tag`: Update `hardened-multus-thick` tag.
   - `dynamicNetworksController.image.tag`: Update `hardened-multus-dynamic-networks-controller` tag.
   - `cniplugins.image.tag`: Update `hardened-cni-plugins` tag (if updated in tandem).
   - `dhcpDaemonSet.image.tag`: Update busybox tag (if updated).
3. If bumping Whereabouts, also update Whereabouts packages first (see [`components/whereabouts.md`](whereabouts.md)).

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Dual Chart Stream Mapping across Branches:
- **`master` & `release-1.37`**:
  - Use standard semver format (e.g., `4.3.208`).
  - Update BOTH `/charts/rke2-multus.yaml` and `/charts/rke2-multus-crd.yaml`.
  - Ensure `package: rke2-multus-crd` and `takeOwnership: true` remain on the CRD entry.
- **`release-1.36` & `release-1.35`**:
  - Use the build metadata suffix format: `4.3.204+v1.3436` (e.g., `4.3.203+v1.3436` -> `4.3.204+v1.3436`).
  - Update `/charts/rke2-multus.yaml` ONLY. Do NOT add `rke2-multus-crd.yaml` to these branches.

### Airgap Image Block (`scripts/build-images`):
```bash
xargs -n1 -t $PULL_CMD << EOF > $BUILD_DIR/images-multus.txt
    ${REGISTRY}/rancher/hardened-multus-cni:<TAG>
    ${REGISTRY}/rancher/hardened-multus-thick:<TAG>
    ${REGISTRY}/rancher/hardened-multus-dynamic-networks-controller:<TAG>
    ${REGISTRY}/rancher/hardened-cni-plugins:<TAG>
    ${REGISTRY}/rancher/hardened-whereabouts:<TAG>
    ${REGISTRY}/rancher/mirrored-library-busybox:1.38.0
EOF
```
- **CRITICAL**: Scope updates strictly inside the `images-multus.txt` block.
  - Do NOT globally replace `hardened-cni-plugins` across the entire file.

### Validation:
- Run `bash scripts/validate-charts`. It automatically passes `rke2-whereabouts.enabled=true` when templating `rke2-multus` and validates all images against `images-multus.txt`.
