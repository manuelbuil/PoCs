# Ingress-NGINX Component Bump Recipe

## 1. Overview
- **Component**: Ingress-NGINX Controller
- **RKE2 Manifest**: `/charts/rke2-ingress-nginx.yaml`
- **Airgap Block**: `images-ingress-nginx.txt` in `scripts/build-images`
- **Primary Image**: `rancher/hardened-ingress-nginx:<TAG>` / `INGRESS_NGINX_PRIME_TAG`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)
- **Package**: `packages/rke2-ingress-nginx`
- **Target Files**:
  - `package.yaml`: Increment `packageVersion` by 1.
  - `generated-changes/patch/values.yaml.patch`: Update image tag and prime tag.

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/rke2-ingress-nginx.yaml`.

### Airgap Image Update (`scripts/build-images`):
- Update `INGRESS_NGINX_PRIME_TAG` or hardened tag in `images-ingress-nginx.txt`.
