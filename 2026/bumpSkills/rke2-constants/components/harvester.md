# Harvester Component Bump Recipe

## 1. Overview
- **Component**: Harvester Cloud Provider & CSI Driver
- **RKE2 Manifests**:
  - `/charts/harvester-cloud-provider.yaml` (`bootstrap: true`)
  - `/charts/harvester-csi-driver.yaml` (`bootstrap: true`)
- **Upstream Releases**: [`harvester/charts`](https://github.com/harvester/charts)
- **Airgap Block in `scripts/build-images`**: `images-harvester.txt`
- **Primary Images**:
  - `${REGISTRY}/rancher/harvester-cloud-provider:<TAG>` (e.g., `v0.2.10`)
  - `${REGISTRY}/rancher/mirrored-kube-vip-kube-vip-iptables:<TAG>` (e.g., `v1.2.4`)
  - `${REGISTRY}/rancher/harvester-csi-driver:<TAG>` (e.g., `v0.2.12`)
  - `${REGISTRY}/rancher/mirrored-longhornio-csi-node-driver-registrar:<TAG>`
  - `${REGISTRY}/rancher/mirrored-longhornio-csi-resizer:<TAG>`
  - `${REGISTRY}/rancher/mirrored-longhornio-csi-provisioner:<TAG>`
  - `${REGISTRY}/rancher/mirrored-longhornio-csi-attacher:<TAG>`
  - `${REGISTRY}/rancher/mirrored-longhornio-csi-snapshotter:<TAG>`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)

Harvester maintains two packages in `rke2-charts`:
1. `packages/harvester-cloud-provider`
2. `packages/harvester-csi-driver`

### A. Harvester Cloud Provider:
- **`package.yaml`**: Update `url:` to the new upstream tarball (e.g., `.../harvester-cloud-provider-0.2.17/harvester-cloud-provider-0.2.17.tgz`) and set `packageVersion: 00` (or `01`).
- **`generated-changes/dependencies/kube-vip/dependency.yaml`**: Update `url:` to match the same upstream tarball URL.
- **`generated-changes/patch/Chart.yaml.patch`**: Update `catalog.cattle.io/upstream-version` and `appVersion` to match the upstream chart.
- If upstream chart structure changed, regenerate patches:
  ```bash
  env PACKAGE=harvester-cloud-provider ./bin/charts-build-scripts prepare
  env PACKAGE=harvester-cloud-provider ./bin/charts-build-scripts patch
  env PACKAGE=harvester-cloud-provider ./bin/charts-build-scripts clean
  ```

### B. Harvester CSI Driver:
- **`package.yaml`**: Update `url:` to the new upstream tarball (e.g., `.../harvester-csi-driver-0.1.35/harvester-csi-driver-0.1.35.tgz`) and set `packageVersion: 01`.
- Regenerate patches:
  ```bash
  env PACKAGE=harvester-csi-driver ./bin/charts-build-scripts prepare
  env PACKAGE=harvester-csi-driver ./bin/charts-build-scripts patch
  env PACKAGE=harvester-csi-driver ./bin/charts-build-scripts clean
  ```

- Commit with `-s`, open PR to `main-source`, and await merge + CI release.

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/harvester-cloud-provider.yaml` (format: `<upstream_version><packageVersion>`, e.g., `0.2.1700`).
- Update `version:` for `/charts/harvester-csi-driver.yaml` (format: `<upstream_version><packageVersion>`, e.g., `0.1.3501`).
- Both maintain `bootstrap: true`.

### Airgap Image Block (`scripts/build-images`):
- Inside `images-harvester.txt`, update the respective image tags:
  ```bash
  xargs -n1 -t $PULL_CMD << EOF > $BUILD_DIR/images-harvester.txt
      ${REGISTRY}/rancher/harvester-cloud-provider:<TAG>
      ${REGISTRY}/rancher/mirrored-kube-vip-kube-vip-iptables:<TAG>
      ${REGISTRY}/rancher/harvester-csi-driver:<TAG>
      ${REGISTRY}/rancher/mirrored-longhornio-csi-node-driver-registrar:<TAG>
      ${REGISTRY}/rancher/mirrored-longhornio-csi-resizer:<TAG>
      ${REGISTRY}/rancher/mirrored-longhornio-csi-provisioner:<TAG>
      ${REGISTRY}/rancher/mirrored-longhornio-csi-attacher:<TAG>
      ${REGISTRY}/rancher/mirrored-longhornio-csi-snapshotter:<TAG>
  EOF
  ```

### Active Release Branches:
- Supported and maintained across all active branches (`master`, `release-1.37`, `release-1.36`, `release-1.35`).

### Validation:
- Run `bash scripts/validate-charts`.
