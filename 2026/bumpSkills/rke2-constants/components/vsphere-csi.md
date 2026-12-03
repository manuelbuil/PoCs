# vSphere CSI Component Bump Recipe

## 1. Overview
- **Component**: VMware vSphere Container Storage Interface (CSI) Driver & Syncer
- **RKE2 Manifest**: `/charts/rancher-vsphere-csi.yaml` (`bootstrap: true`)
- **Upstream Source Chart**: [`rancher/vsphere-charts`](https://github.com/rancher/vsphere-charts) (`charts/rancher-vsphere-csi`)
- **Airgap Block in `scripts/build-images`**: `images-vsphere.txt` (shared with CPI)
- **Primary Images**:
  - **Prime / Hardened** (`if [ "${REGISTRY}" != "docker.io" ]`):
    - `rancher/hardened-vsphere-csi-driver:<TAG>` — Built by [`rancher/image-build-vsphere-csi-driver`](https://github.com/rancher/image-build-vsphere-csi-driver) (target: `vsphere-csi`)
    - `rancher/hardened-vsphere-csi-syncer:<TAG>` — Built by [`rancher/image-build-vsphere-csi-driver`](https://github.com/rancher/image-build-vsphere-csi-driver) (target: `syncer`)
    - `rancher/hardened-csi-node-driver-registrar:<TAG>` — Built by [`rancher/image-build-csi-node-driver-registrar`](https://github.com/rancher/image-build-csi-node-driver-registrar)
    - `rancher/hardened-csi-resizer:<TAG>` — Built by [`rancher/image-build-csi-resizer`](https://github.com/rancher/image-build-csi-resizer)
    - `rancher/hardened-livenessprobe:<TAG>` — Built by [`rancher/image-build-livenessprobe`](https://github.com/rancher/image-build-livenessprobe)
    - `rancher/hardened-csi-attacher:<TAG>` — Built by [`rancher/image-build-csi-attacher`](https://github.com/rancher/image-build-csi-attacher)
    - `rancher/hardened-csi-provisioner:<TAG>` — Built by [`rancher/image-build-csi-provisioner`](https://github.com/rancher/image-build-csi-provisioner)
    - `rancher/hardened-csi-snapshotter:<TAG>` — Built by [`rancher/image-build-external-snapshotter`](https://github.com/rancher/image-build-external-snapshotter)
  - **Docker Hub Mirrored** (`else` block):
    - `rancher/mirrored-cloud-provider-vsphere-csi-release-driver:<TAG>`
    - `rancher/mirrored-cloud-provider-vsphere-csi-release-syncer:<TAG>`
    - `rancher/mirrored-sig-storage-csi-node-driver-registrar:<TAG>`
    - `rancher/mirrored-sig-storage-csi-resizer:<TAG>`
    - `rancher/mirrored-sig-storage-livenessprobe:<TAG>`
    - `rancher/mirrored-sig-storage-csi-attacher:<TAG>`
    - `rancher/mirrored-sig-storage-csi-provisioner:<TAG>`
    - `rancher/hardened-csi-snapshotter:<TAG>`

---

## 2. Upstream Source Chart Workflow (`rancher/vsphere-charts`)

When hardened image tags or upstream CSI versions are updated:
1. In `charts/rancher-vsphere-csi/values.yaml`:
   - Under `image`: update `primeTag` (e.g., `v3.8.0-build20261111`).
   - Under sidecars (`csiAttacher`, `csiResizer`, `livenessProbe`, `vsphereSyncer`, `csiProvisioner`, `csiSnapshotter`, `nodeDriverRegistrar`): update matching `primeTag` values.
2. In `charts/rancher-vsphere-csi/Chart.yaml`:
   - Increment `version:` (e.g., `3.8.0-rancher1` -> `3.8.0-rancher2`).
3. **DO NOT ADD NEW TESTS**:
   - **CRITICAL**: Do **NOT** add new test cases or test tables in `tests/unit/` (such as `tests/unit/csi_template_test.go`). Maintainers do not want new rendering tests added for bump PRs (see [rancher/vsphere-charts PR #202](https://github.com/rancher/vsphere-charts/pull/202)).
   - Only validate syntax with `helm lint ./charts/rancher-vsphere-csi/` and run existing tests (`go test -tags helm ./tests/unit ...`) without modifying test files.
4. Commit with `-s`, open PR to `main` of `rancher/vsphere-charts`, and merge. Note the merged commit SHA.

---

## 3. RKE2-Charts Workflow (`rancher/rke2-charts`)
- **Package**: `packages/rancher-vsphere-csi`
- **Target File**: `packages/rancher-vsphere-csi/package.yaml`
  - Update `commit:` to the merged commit SHA from `rancher/vsphere-charts`.
  - Notice that `packageVersion` is omitted for vsphere packages (chart version is taken directly from `Chart.yaml`).
  ```yaml
  url: https://github.com/rancher/vsphere-charts.git
  subdirectory: charts/rancher-vsphere-csi
  commit: <MERGED_COMMIT_SHA>
  ```
- Commit with `-s`, push, and open PR targeting `main-source`.
- **PAUSE FOR HUMAN MERGE & CI ASSETS RELEASE**.

---

## 4. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/rancher-vsphere-csi.yaml` (e.g., `3.8.0-rancher2`).
- `bootstrap: true` is standard for vSphere CSI.

### Airgap Image Block (`scripts/build-images`):
- Inside `images-vsphere.txt`:
  - Update hardened CSI driver and sidecar tags under the Prime registry block.
  - If upstream versions changed, update `mirrored-*` tags under the Docker Hub block.
  - **CRITICAL**: Do NOT touch `hardened-cloud-provider-vsphere` unless CPI is also being bumped in tandem.
- **Architecture guard**: The vSphere block is wrapped in `if [ "${GOARCH}" != "arm64" ]`.

### Validation:
- Run `bash scripts/validate-charts`.
- Note: `scripts/validate-charts` specifically sets:
  ```bash
  csiController.csiResizer.enabled=true,global.prime.enabled=true,blockVolumeSnapshot.enabled=true
  ```
  This forces Helm to template all CSI sidecars with their Prime hardened images to guarantee they match the airgap list in `images-vsphere.txt`.
