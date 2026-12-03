# Cilium Component Bump Recipe

## 1. Overview
- **Component**: Cilium CNI
- **RKE2 Manifest**: `/charts/rke2-cilium.yaml`
- **Airgap Block**: `images-cilium.txt` in `scripts/build-images`
- **Primary Images**: `hardened-cilium`, `hardened-cilium-operator`, `hardened-cni-plugins`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)
- **Package**: `packages/rke2-cilium`
- **Target Files**:
  - `package.yaml`: Increment `packageVersion` by 1.
  - `generated-changes/patch/values.yaml.patch`: Update image tags.

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/rke2-cilium.yaml`.

### Airgap Block Scope Warning (`scripts/build-images`):
- **CRITICAL**: When updating `hardened-cni-plugins`, scope the search and replacement **strictly inside the `images-cilium.txt` block**.
- Do NOT perform global search-and-replace for `hardened-cni-plugins` because release branches may intentionally keep older `hardened-cni-plugins` tags for Multus or Flannel.
