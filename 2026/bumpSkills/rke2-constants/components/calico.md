# Calico Component Bump Recipe

## 1. Overview
- **Component**: Calico CNI Plugin & Tigera Operator
- **RKE2 Manifests**:
  - `/charts/rke2-calico.yaml` (`bootstrap: true`)
  - `/charts/rke2-calico-crd.yaml` (`bootstrap: true`, `package: rke2-calico-crd`)
- **Airgap Block**: `images-calico.txt` in `scripts/build-images`
- **Primary Images**:
  - **Prime / Hardened** (`if [ "${REGISTRY}" != "docker.io" ]`):
    - `rancher/hardened-calico-operator:<OPERATOR_TAG>` (e.g., `v1.44.1-build20261118`)
    - `rancher/hardened-calico-calico:<CALICO_TAG>` (e.g., `v3.33.1-build20261130`)
    - `rancher/hardened-calico-node:<CALICO_TAG>`
    - `rancher/hardened-calico-envoy-gateway:<CALICO_TAG>`
    - `rancher/hardened-calico-envoy-proxy:<CALICO_TAG>`
    - `rancher/hardened-calico-envoy-ratelimit:<CALICO_TAG>`
    - `rancher/hardened-calico-third-party-cni-plugins:<CALICO_TAG>`
    - `rancher/hardened-calico-whisker:<CALICO_TAG>`
  - **Docker Hub Mirrored** (`else` block):
    - `rancher/mirrored-calico-operator:<OPERATOR_VERSION>` (e.g., `v1.44.1`)
    - `rancher/mirrored-calico-calico:<CALICO_VERSION>` (e.g., `v3.33.1`)
    - `rancher/mirrored-calico-node:<CALICO_VERSION>`
    - `rancher/mirrored-calico-envoy-gateway:<CALICO_VERSION>`
    - `rancher/mirrored-calico-envoy-proxy:<CALICO_VERSION>`
    - `rancher/mirrored-calico-envoy-ratelimit:<CALICO_VERSION>`
    - `rancher/mirrored-calico-third-party-cni-plugins:<CALICO_VERSION>`
    - `rancher/mirrored-calico-whisker:<CALICO_VERSION>`

---

## 2. RKE2-Charts Workflow (`rancher/rke2-charts`)

Calico is composed of two packages in `rke2-charts`:
1. `packages/rke2-calico`: Main Tigera Operator chart deploying Calico.
2. `packages/rke2-calico-crd`: Calico Custom Resource Definitions.

### Scenario A: Hardened Image / Build Tag Bump (Standard Monthly Release)
Only `packages/rke2-calico` requires modification:
1. **`packages/rke2-calico/package.yaml`**:
   - Increment `packageVersion` by 1 (e.g., `03` -> `04`).
2. **`packages/rke2-calico/generated-changes/patch/values.yaml.patch`**:
   - Under `global.prime.operator`: update `version:` if the Tigera Operator build tag changed.
   - Under `global.prime.imageTagOverrides`: update all 7 Calico images (`calico`, `envoy-gateway`, `envoy-proxy`, `envoy-ratelimit`, `node`, `third-party-cni-plugins`, `whisker`) to the new build tag.

### Scenario B: Upstream Calico Version Upgrade (e.g., `v3.33.1` -> `v3.33.2`)
Both packages must be updated:
1. **`packages/rke2-calico`**:
   - `package.yaml`: Update `url:` to the new upstream Tigera Operator archive (e.g., `.../releases/download/v3.33.2/tigera-operator-v3.33.2.tgz`) and reset `packageVersion: 01`.
   - `generated-changes/patch/values.yaml.patch`: Update upstream defaults (`tigeraOperator.version`, `calicoctl.tag`) and `global.prime` overrides.
   - Regenerate patches via `charts-build-scripts`:
     ```bash
     env PACKAGE=rke2-calico ./bin/charts-build-scripts prepare
     env PACKAGE=rke2-calico ./bin/charts-build-scripts patch
     env PACKAGE=rke2-calico ./bin/charts-build-scripts clean
     ```
2. **`packages/rke2-calico-crd`**:
   - `package.yaml`: Update `url:` to `.../releases/download/v3.33.2/crd.projectcalico.org.v1-v3.33.2.tgz` and reset `packageVersion: 01`.
   - `generated-changes/patch/Chart.yaml.patch`: Update `appVersion:` and `version:` to new semver.
   - Regenerate patches via `charts-build-scripts`:
     ```bash
     env PACKAGE=rke2-calico-crd ./bin/charts-build-scripts prepare
     env PACKAGE=rke2-calico-crd ./bin/charts-build-scripts patch
     env PACKAGE=rke2-calico-crd ./bin/charts-build-scripts clean
     ```

---

## 3. RKE2 Workflow (`rancher/rke2`)

### Chart Versions (`charts/chart_versions.yaml`):
- Update `version:` for `/charts/rke2-calico.yaml` (format: `<semver><packageVersion>`, e.g., `3.33.104` -> `3.33.105`).
- If `rke2-calico-crd` was updated: update `version:` for `/charts/rke2-calico-crd.yaml` (e.g., `3.33.101` -> `3.33.201`).
- Ensure `package: rke2-calico-crd` remains configured on the CRD manifest entry across all branches.

### Airgap Image Blocks (`scripts/build-images`):
- **`images-calico.txt` (Prime block)**:
  - Update `hardened-calico-operator:<TAG>` (if operator bumped).
  - Update all 7 Calico images (`hardened-calico-calico`, `hardened-calico-node`, `hardened-calico-envoy-gateway`, `hardened-calico-envoy-proxy`, `hardened-calico-envoy-ratelimit`, `hardened-calico-third-party-cni-plugins`, `hardened-calico-whisker`).
- **`images-calico.txt` (Docker Hub mirrored block)**:
  - If upstream Calico version changed, update `mirrored-calico-*` versions to match.
- **Canal cross-component awareness (`images-canal.txt`)**:
  - Standalone Calico (`rke2-calico`) and Canal (`rke2-canal`) are **independent bumps**.
  - Bumping Calico does NOT touch Canal charts or Canal airgap images.
  - Notice Canal uses `${REGISTRY}/rancher/hardened-calico:<TAG>` (unprefixed `hardened-calico`), whereas standalone Calico uses `hardened-calico-calico` in `images-calico.txt`. Do NOT touch `images-canal.txt` when bumping Calico.

### Windows Runtime (`Dockerfile.windows`) & Validation (`scripts/validate`):
- **CRITICAL**: `scripts/validate` enforces that `CALICO_WINDOWS_VERSION` matches `CALICO_LINUX_VERSION` (derived by stripping the two packageVersion digits from `charts/chart_versions.yaml`):
  ```bash
  CALICO_LINUX_VERSION=$(yq '.charts[] | select(.filename == "/charts/rke2-calico.yaml").version' charts/chart_versions.yaml | cut -d ',' -f 1 | sed 's/..$//')
  ```
- If upstream Calico version changed (e.g., `3.33.1` -> `3.33.2`):
  1. Update `ENV CALICO_VERSION="v3.33.2"` in `Dockerfile.windows`.
  2. Compute the new sha256 checksum for `calico-windows-v3.33.2.zip`:
     ```bash
     gh api repos/projectcalico/calico/releases/tags/v3.33.2 --jq '.assets[] | select(.name == "calico-windows-v3.33.2.zip") | .digest' | cut -d':' -f2
     ```
  3. Update the sha256 checksum verification line in `Dockerfile.windows`.
- If only bumping build tag / package version: `Dockerfile.windows` does not change.
