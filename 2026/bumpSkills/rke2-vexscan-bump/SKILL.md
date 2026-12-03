---
name: rke2-vexscan-bump
description: Ingests an RKE2 VEX scan report (HTML or JSON URL/file) to find container images marked 'NEEDS UPDATE', maps them to their respective RKE2 components, and orchestrates component bumps via rke2-component-bump.
---

# RKE2 VEX Scan Bump Orchestrator Skill

This skill automates the ingestion and triage of daily RKE2 VEX scan reports (such as `https://cwayne18.github.io/rke2-vexscan/<scan-id>/index.html` or local report files). It extracts all images marked with staleness status **`NEEDS UPDATE`**, maps them to their target RKE2 components in `rke2-constants`, and coordinates their bumps by invoking **`rke2-component-bump`**.

---

## 1. Core Mandates

1. **USER CONFIRMATION FIRST**: Never begin opening PRs or creating issues without first displaying the triage summary and confirming which components to bump.
2. **REGISTRY VERIFICATION**: Always verify image tags exist in the registry (`verify-suse-registry`) before opening PRs.
3. **NEVER AUTOMERGE PRS**: All PRs in `rke2-charts` and `rke2` must remain open for human review and CI verification.
4. **COORDINATE VIA `rke2-component-bump`**: For packaged Helm chart components, delegate execution to `rke2-component-bump`.

---

## 2. Step-by-Step Workflow

```
User provides Scan URL or File Path
              │
              ▼
   Step 1: Parse Scan Report
   (scripts/parse_vexscan.py <SOURCE> --json)
              │
              ▼
   Step 2: Present Triage Summary
   (Display components needing update & target tags)
              │
              ▼
   Step 3: Confirm with User (ask_user)
   (User selects all or specific components)
              │
              ▼
   Step 4: Orchestrate Component Bumps
   ├── For packaged charts: Invoke rke2-component-bump
   └── For core RKE2 variables: Update scripts/version.sh directly
```

---

### Step 1: Parse Scan Report

Run the bundled parser script against the provided URL or file:

```bash
python3 /home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/rke2-vexscan-bump/scripts/parse_vexscan.py <SOURCE> --json
```

The script parses both HTML tables (`<table class="report-table">...`) and raw JSON reports (`reports/<scan-id>.json`). It outputs:
- `total_scanned`: Number of scanned images.
- `needs_update_count`: Number of images requiring bump.
- `components_to_bump`: Grouped dictionary mapping RKE2 component names to their list of updated images and target tags.

---

### Step 2: Present Triage Summary

Format the results into a concise table for the user:

```markdown
| Component | Image | Current Tag | Target Tag |
| :--- | :--- | :--- | :--- |
| **vsphere-cpi** | `hardened-cloud-provider-vsphere` | `v1.37.0-build20261020` | `v1.37.0-build20261110` |
| **vsphere-csi** | `hardened-csi-node-driver-registrar` | `v2.14.0-build20261110` | `v2.17.0-build20260722` |
| **vsphere-csi** | `hardened-csi-resizer` | `v2.0.0-build20261110` | `v2.2.1-rc1-build20260702` |
| **vsphere-csi** | `hardened-livenessprobe` | `v2.17.0-build20261110` | `v2.19.0-build20260722` |
| **vsphere-csi** | `hardened-csi-attacher` | `v4.10.0-build20261110` | `v4.12.0-build20260722` |
| **vsphere-csi** | `hardened-csi-provisioner` | `v4.0.1-build20261110` | `v6.3.0-build20260722` |
| **cni-plugins** | `hardened-cni-plugins` | `v1.10.0-build20261110` | `v1.10.0-build20261120` |
| **rke2-cloud-provider** | `rke2-cloud-provider` | `v1.37-r2-build20261116` | `v1.37.2-...-build20261021` |
```

---

### Step 3: Interactive Confirmation (`ask_user`)

Prompt the user to choose which components to bump:
- **All components**: Proceed sequentially through all detected components.
- **Select specific components**: Pick individual components (e.g., `vsphere-csi` only).

---

### Step 4: Component Bump Execution

For each confirmed component:

#### A. Packaged Helm Charts:
Invoke **`rke2-component-bump`** passing the component name and target tag:
- The orchestrator will:
  1. Check SUSE registry via `verify-suse-registry`.
  2. Bump `rke2-charts` via `rke2-charts-package-bump` and pause for human merge.
  3. Create master PR and backport issues/PRs in `rancher/rke2` via `rke2-backport-generator`.

#### B. Multi-Image Bundled Components (e.g. `vsphere-csi`):
- When multiple sidecars belonging to `vsphere-csi` need updates simultaneously, bundle them into a single update in `rancher/vsphere-charts` (`charts/rancher-vsphere-csi/values.yaml`) before bumping `packages/rancher-vsphere-csi` in `rke2-charts`.

#### C. Core RKE2 System Images (Non-Chart):
- For images configured directly in `scripts/version.sh` (such as `rke2-cloud-provider` `$CCM_VERSION`, `hardened-etcd` `$ETCD_IMAGE_TAG`, `klipper-helm` `$KLIPPERHELM_VERSION`, `klipper-lb` `$KLIPPERLB_VERSION`):
  1. Create master PR updating `scripts/version.sh` and `scripts/build-images`.
  2. Create backports across active release branches via `rke2-backport-generator`.

---

## 3. Image to Component Reference

| Image Pattern | RKE2 Component | Component Recipe |
| :--- | :--- | :--- |
| `hardened-cloud-provider-vsphere` | `vsphere-cpi` | [`components/vsphere-cpi.md`](../rke2-constants/components/vsphere-cpi.md) |
| `hardened-vsphere-csi-*`, `hardened-csi-*`, `hardened-livenessprobe` | `vsphere-csi` | [`components/vsphere-csi.md`](../rke2-constants/components/vsphere-csi.md) |
| `hardened-traefik` | `traefik` | [`components/traefik.md`](../rke2-constants/components/traefik.md) |
| `hardened-coredns`, `hardened-dns-node-cache` | `coredns` | [`components/coredns.md`](../rke2-constants/components/coredns.md) |
| `hardened-k8s-metrics-server`, `hardened-addon-resizer` | `metrics-server` | [`components/metrics-server.md`](../rke2-constants/components/metrics-server.md) |
| `hardened-snapshot-controller` | `snapshot-controller` | [`components/snapshot-controller.md`](../rke2-constants/components/snapshot-controller.md) |
| `hardened-flannel` | `flannel` | [`components/flannel.md`](../rke2-constants/components/flannel.md) |
| `hardened-calico` | `canal` | [`components/canal.md`](../rke2-constants/components/canal.md) |
| `hardened-calico-*` | `calico` | [`components/calico.md`](../rke2-constants/components/calico.md) |
| `hardened-multus-*` | `multus` | [`components/multus.md`](../rke2-constants/components/multus.md) |
| `hardened-whereabouts` | `whereabouts` | [`components/whereabouts.md`](../rke2-constants/components/whereabouts.md) |
| `kube-webhook-certgen`, `nginx-ingress-controller` | `ingress-nginx` | [`components/ingress-nginx.md`](../rke2-constants/components/ingress-nginx.md) |
| `rke2-security-responder` | `security-responder` | [`components/security-responder.md`](../rke2-constants/components/security-responder.md) |
| `harvester-*` | `harvester` | [`components/harvester.md`](../rke2-constants/components/harvester.md) |
| `hardened-cilium*` | `cilium` | [`components/cilium.md`](../rke2-constants/components/cilium.md) |
