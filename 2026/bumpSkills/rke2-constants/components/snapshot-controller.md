# Snapshot Controller Component Bump Recipe

## 1. Overview
- **Component**: CSI Snapshot Controller & CRDs
- **RKE2 Manifests**: `/charts/rke2-snapshot-controller.yaml` and `/charts/rke2-snapshot-controller-crd.yaml`
- **Airgap Block**: `images-core.txt` in `scripts/build-images`
- **Primary Image**: `rancher/hardened-snapshot-controller:<TAG>`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)
- **Package**: `packages/rke2-snapshot-controller`
- **Target Files**:
  - `package.yaml`: Increment `packageVersion` by 1.
  - `generated-changes/patch/values.yaml.patch`: Update image tag.
  - `templates/crd-template/Chart.yaml`: Update `appVersion:` to match upstream semver (e.g., `v8.7.0`). If upstream chart version changed, update `version:` as well.

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for **both** `/charts/rke2-snapshot-controller.yaml` and `/charts/rke2-snapshot-controller-crd.yaml`.
- Ensure `package: rke2-snapshot-controller-crd` is present on the CRD entry if assets are stored separately under `assets/rke2-snapshot-controller-crd/`.

### Airgap Image Update (`scripts/build-images`):
- Update `hardened-snapshot-controller:<TAG>` inside `images-core.txt`.
