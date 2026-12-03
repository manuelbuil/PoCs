# Whereabouts Component Bump Recipe

## 1. Overview
- **Component**: Whereabouts IPAM CNI Plugin
- **Architecture**: **Embedded dependency of Multus**.
- **`rke2-charts` Flag**: `doNotRelease: true` (Whereabouts is not published as an independent chart asset; it is embedded and packaged directly inside the `rke2-multus` chart).
- **RKE2 Manifest**: None directly (deployed as part of `/charts/rke2-multus.yaml`).
- **Airgap Block in `scripts/build-images`**: `images-multus.txt`
- **Primary Image**: `${REGISTRY}/rancher/hardened-whereabouts:<TAG>` (e.g., `v0.9.4-build20261127`)

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)

Whereabouts maintains **two parallel package directories** corresponding to the Multus package streams:
1. `packages/rke2-whereabouts` (embedded by `packages/rke2-multus`)
2. `packages/rke2-whereabouts-1.34-1.36` (embedded by `packages/rke2-multus-1.34-1.36`)

### Required Updates (Whereabouts Packages):
1. **`charts/values.yaml`** (both packages):
   - Update `image.tag` to the new `hardened-whereabouts` tag (e.g., `v0.9.4-build20261127`).
2. **`package.yaml`** (both packages):
   - Increment `packageVersion` by 1. Note that both files contain `doNotRelease: true`.
3. If the upstream Whereabouts chart version changed:
   - In `packages/rke2-whereabouts-1.34-1.36/charts/Chart.yaml`, ensure the version retains the `+v1.3436` suffix (e.g., `0.9.4+v1.3436`).

### Propagate to Multus Packages:
Because Whereabouts is an embedded subchart, bumping Whereabouts **requires bumping Multus in `rke2-charts`**:
1. In `packages/rke2-multus/package.yaml` and `packages/rke2-multus-1.34-1.36/package.yaml`:
   - Increment `packageVersion` by 1.
2. In `packages/rke2-multus/charts/Chart.yaml` and `packages/rke2-multus-1.34-1.36/charts/Chart.yaml`:
   - Update `dependencies[name=rke2-whereabouts].version` if the Whereabouts chart version changed.
3. Commit with `-s`, open PR to `main-source`, and await merge.

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Because Whereabouts is embedded in Multus, update the Multus chart version entries:
  - **`master` & `release-1.37`**: Update `version:` on `/charts/rke2-multus.yaml` and `/charts/rke2-multus-crd.yaml`.
  - **`release-1.36` & `release-1.35`**: Update `version:` on `/charts/rke2-multus.yaml` (maintaining `+v1.3436` suffix).

### Airgap Image Block (`scripts/build-images`):
- Inside `images-multus.txt`, update the Whereabouts image tag:
  ```bash
  ${REGISTRY}/rancher/hardened-whereabouts:<NEW_TAG>
  ```
- **Active Release Branches**: Maintained across all active branches (`master`, `release-1.37`, `release-1.36`, `release-1.35`).

### Validation:
- Run `bash scripts/validate-charts`. Multus validation automatically templates the embedded Whereabouts subchart (`rke2-whereabouts.enabled=true`) and validates the `hardened-whereabouts` image against `images-multus.txt`.
