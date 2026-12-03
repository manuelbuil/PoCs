# Metrics Server Component Bump Recipe

## 1. Overview
- **Component**: Metrics Server
- **RKE2 Manifest**: `/charts/rke2-metrics-server.yaml`
- **Airgap Block**: `images-core.txt` in `scripts/build-images`
- **Primary Images**:
  - `rancher/hardened-k8s-metrics-server:<TAG>`
  - `rancher/hardened-addon-resizer:<TAG>`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)
- **Package**: `packages/rke2-metrics-server`
- **Target Files**:
  - `package.yaml`: Increment `packageVersion` by 1.
  - `generated-changes/patch/values.yaml.patch`: Update image tags.

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/rke2-metrics-server.yaml`.

### Airgap Image Update (`scripts/build-images`):
- Update `hardened-k8s-metrics-server:<TAG>` and `hardened-addon-resizer:<TAG>` inside `images-core.txt`.
