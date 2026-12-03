# Gateway API CRD Component Bump Recipe

## 1. Overview
- **Component**: Kubernetes Gateway API CRDs
- **RKE2 Manifests**:
  - `master` & `release-1.37`: `/charts/rke2-gateway-api-crd.yaml`
  - `release-1.36` & `release-1.35`: `/charts/rke2-traefik.yaml` & `/charts/rke2-traefik-crd.yaml`
- **Airgap Block**: *None* (Gateway API contains purely CRD manifests, no container images).
- **Primary Inputs**: `$GATEWAY_API_VERSION` (e.g., `v1.6.2`) and `$GATEWAY_API_SEMVER` (e.g., `1.6.2`).

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)
Gateway API updates require updating **two packages** on `main-source` in a single consolidated PR:

### A. Standalone Modern Chart: `packages/rke2-gateway-api-crd`
1. Update standard CRDs from upstream `standard-install.yaml` and add annotation:
   `helm.sh/resource-policy: keep`
2. Extract experimental-only CRDs from upstream `experimental-install.yaml`.
3. Update `package.yaml` and `charts/Chart.yaml` `version` and `appVersion`.
4. *Automated Helper*:
   ```bash
   python3 <skill-dir>/scripts/update_crds.py --version $GATEWAY_API_VERSION --charts-dir . --target rke2-gateway-api-crd
   ```

### B. Legacy Bundled CRDs: `packages/rke2-traefik-1.34-1.36`
1. Increment `packageVersion` in `package.yaml`.
2. Update standard Gateway API CRD bundle in `packages/rke2-traefik-1.34-1.36/charts-crd/templates/gateway-standard-install.yaml`.
3. Regenerate patches:
   ```bash
   env PACKAGE=rke2-traefik-1.34-1.36 ./bin/charts-build-scripts prepare
   env PACKAGE=rke2-traefik-1.34-1.36 ./bin/charts-build-scripts patch
   env PACKAGE=rke2-traefik-1.34-1.36 ./bin/charts-build-scripts clean
   ```

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Branch-Specific Manifest Strategy:
- **`master` & `release-1.37`**:
  - Update `version:` under `/charts/rke2-gateway-api-crd.yaml` in `charts/chart_versions.yaml` to `$RKE2_GATEWAY_CHART_VERSION`.
- **`release-1.36` & `release-1.35`**:
  - `/charts/rke2-gateway-api-crd.yaml` **does not exist** on these branches.
  - Instead, update both `rke2-traefik` and `rke2-traefik-crd` entries in `charts/chart_versions.yaml` to `$RKE2_TRAEFIK_CHART_VERSION` (since Gateway API CRDs are bundled within Traefik on legacy branches).
