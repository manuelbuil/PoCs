# Traefik Component Bump Recipe

## 1. Overview
- **Component**: Traefik Ingress Controller
- **RKE2 Manifests**: `/charts/rke2-traefik.yaml` and `/charts/rke2-traefik-crd.yaml`
- **Airgap Block**: `images-core.txt` in `scripts/build-images`
- **Primary Image**: `rancher/hardened-traefik:<TAG>`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)
Traefik maintains **two parallel package directories** on `main-source`:
1. `packages/rke2-traefik` (modern stream)
2. `packages/rke2-traefik-1.34-1.36` (legacy stream)

### Required Updates (Both Packages):
1. **`package.yaml`**:
   - If bumping image only: Increment `packageVersion` by 1.
   - If bumping chart version: Update upstream archive URL and set `packageVersion: 01`.
2. **`generated-changes/patch/values.yaml.patch`**:
   - Update `tag:` under the Traefik image repository to `$IMAGE_TAG`.
3. **`templates/crd-template/Chart.yaml`**:
   - Update `appVersion:` to match the upstream Traefik semver (e.g., `v3.7.20`).
   - If chart version changed, update `version:` to match.

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Dual Chart Stream Mapping across Branches:
- **`master` & `release-1.37`**: Use the **`42.x`** chart stream (e.g., `42.4.202`).
- **`release-1.36` & `release-1.35`**: Use the **`40.x`** chart stream (e.g., `40.1.28`).

### Chart Configuration Rules (`charts/chart_versions.yaml`):
- Ensure `package: rke2-traefik-crd` is present on the `/charts/rke2-traefik-crd.yaml` entry across all branches.
- Remove obsolete package overrides (such as `package: rke2-traefik-1.34-1.36`).

### Airgap Image Update (`scripts/build-images`):
- Update `hardened-traefik:<TAG>` inside `images-core.txt`.
- Note: In older release branches (1.35), verify if `hardened-traefik` is located in `images-core.txt` or `images-traefik.txt`.
