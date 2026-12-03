# CoreDNS Component Bump Recipe

## 1. Overview
- **Component**: CoreDNS Cluster DNS
- **RKE2 Manifest**: `/charts/rke2-coredns.yaml`
- **Airgap Block**: `images-core.txt` in `scripts/build-images`
- **Primary Images**:
  - `rancher/hardened-coredns:<TAG>`
  - `rancher/hardened-cluster-autoscaler:<TAG>`
  - `rancher/hardened-dns-node-cache:<TAG>`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)
- **Package**: `packages/rke2-coredns`
- **Target Files**:
  - `package.yaml`: Increment `packageVersion` by 1.
  - `generated-changes/patch/values.yaml.patch`: Update image tags.

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/rke2-coredns.yaml`.

### Airgap Image Update (`scripts/build-images`):
- Inspect `values.yaml` in the updated chart tarball to confirm whether `hardened-cluster-autoscaler` and `hardened-dns-node-cache` tags also changed.
- Update the corresponding image tags inside `images-core.txt`.
