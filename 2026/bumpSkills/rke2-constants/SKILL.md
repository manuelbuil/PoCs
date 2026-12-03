---
name: rke2-constants
description: Central configuration and constants for RKE2 component bumps. Defines active release cycle milestones, maintained release branches, remote endpoints, user identity, and an index of component-specific recipes.
---

# RKE2 Bump Constants & Shared Configuration

This skill provides the single source of truth for all shared constants, active release cycle configurations, branch matrices, and component mapping rules across both **`rke2-charts`** (`rancher/rke2-charts`) and **`rke2`** (`rancher/rke2`).

---

## 1. Active Release Cycle & Identity Configuration

*Identity values can be dynamically configured by running the `rke2-init-identity` skill.*

- **Active Milestone Name**: `2026-12 Release Cycle`
- **RKE2 Milestone ID**: `373` *(on `rancher/rke2`)*
- **Default Issue Assignee**: `manuelbuil`
- **Default Git Author**: `Manuel Buil <mbuil@suse.com>`
- **DCO Sign-off Trailer**: `Signed-off-by: Manuel Buil <mbuil@suse.com>`

---

## 2. Maintained Release Branches Matrix

In general, all components operate identically across all release branches. Specific component variations (such as Traefik or Gateway API having different chart streams per branch) are documented in their respective component recipe files under `components/`.

- **Default / Development Branch**: `master`
- **Active Release Branches**:
  1. `release-1.37`
  2. `release-1.36`
  3. `release-1.35`

---

## 3. Remote Endpoints & Registries

- **Primary Container Registry**: `registry.suse.com/rancher`
- **Registry Auth Endpoint**: `https://scc.suse.com/api/registry/authorize`
- **RKE2 Upstream Git Remote**: `git@github.com:rancher/rke2.git`
- **RKE2-Charts Upstream Git Remote**: `git@github.com:rancher/rke2-charts.git`
- **Chart Asset Base URL**: `https://rke2-charts.rancher.io/assets/`

---

## 4. Component Mapping Index

For detailed procedural instructions, patch file paths, branch rules, and gotchas, load the dedicated component recipe from the **`components/`** directory:

| Component | `rke2-charts` Package(s) | `rke2` Manifest(s) | `rke2` Airgap Block | Recipe File |
| :--- | :--- | :--- | :--- | :--- |
| **Traefik** | `rke2-traefik`<br>`rke2-traefik-1.34-1.36` | `/charts/rke2-traefik.yaml`<br>`/charts/rke2-traefik-crd.yaml` | `images-core.txt` | [`components/traefik.md`](components/traefik.md) |
| **Gateway API CRD** | `rke2-gateway-api-crd`<br>`rke2-traefik-1.34-1.36` | `/charts/rke2-gateway-api-crd.yaml` (master/1.37)<br>`/charts/rke2-traefik.yaml` & `crd.yaml` (1.35-1.36) | *None* (pure CRDs) | [`components/gateway-api.md`](components/gateway-api.md) |
| **Flannel** | `rke2-flannel` | `/charts/rke2-flannel.yaml` | `images-flannel.txt`<br>`images-canal.txt` | [`components/flannel.md`](components/flannel.md) |
| **Calico** | `rke2-calico`<br>`rke2-calico-crd` | `/charts/rke2-calico.yaml`<br>`/charts/rke2-calico-crd.yaml` | `images-calico.txt` | [`components/calico.md`](components/calico.md) |
| **Canal** | `rke2-canal` | `/charts/rke2-canal.yaml` | `images-canal.txt` | [`components/canal.md`](components/canal.md) |
| **Cilium** | `rke2-cilium` | `/charts/rke2-cilium.yaml` | `images-cilium.txt` | [`components/cilium.md`](components/cilium.md) |
| **CoreDNS** | `rke2-coredns` | `/charts/rke2-coredns.yaml` | `images-core.txt` | [`components/coredns.md`](components/coredns.md) |
| **Metrics Server** | `rke2-metrics-server` | `/charts/rke2-metrics-server.yaml` | `images-core.txt` | [`components/metrics-server.md`](components/metrics-server.md) |
| **Snapshot Controller** | `rke2-snapshot-controller` | `/charts/rke2-snapshot-controller.yaml`<br>`/charts/rke2-snapshot-controller-crd.yaml` | `images-core.txt` | [`components/snapshot-controller.md`](components/snapshot-controller.md) |
| **vSphere CPI** | `rancher-vsphere-cpi` | `/charts/rancher-vsphere-cpi.yaml` | `images-vsphere.txt` | [`components/vsphere-cpi.md`](components/vsphere-cpi.md) |
| **vSphere CSI** | `rancher-vsphere-csi` | `/charts/rancher-vsphere-csi.yaml` | `images-vsphere.txt` | [`components/vsphere-csi.md`](components/vsphere-csi.md) |
| **Harvester** | `harvester-cloud-provider`<br>`harvester-csi-driver` | `/charts/harvester-cloud-provider.yaml`<br>`/charts/harvester-csi-driver.yaml` | `images-harvester.txt` | [`components/harvester.md`](components/harvester.md) |
| **Ingress-NGINX** | `rke2-ingress-nginx` | `/charts/rke2-ingress-nginx.yaml` | `images-ingress-nginx.txt` | [`components/ingress-nginx.md`](components/ingress-nginx.md) |
| **Multus** | `rke2-multus`<br>`rke2-multus-1.34-1.36` | `/charts/rke2-multus.yaml`<br>`/charts/rke2-multus-crd.yaml` (master/1.37) | `images-multus.txt` | [`components/multus.md`](components/multus.md) |
| **Whereabouts** | `rke2-whereabouts`<br>`rke2-whereabouts-1.34-1.36` | *Embedded in Multus* | `images-multus.txt` | [`components/whereabouts.md`](components/whereabouts.md) |
| **Security Responder** | `rke2-security-responder` | `/charts/rke2-security-responder.yaml` (master/1.37) | `images-core.txt` | [`components/security-responder.md`](components/security-responder.md) |

---

## 5. Maintenance Procedures

- **When a new monthly release cycle begins**:
  Update `Active Milestone Name` and `RKE2 Milestone ID` in Section 1.
- **When a new Kubernetes minor release occurs**:
  Update the `Active Release Branches` in Section 2 (e.g., adding `release-1.38` and retiring older branches).
- **When switching engineer or machine**:
  Run `rke2-init-identity` to update identity fields in Section 1.
- **When adding support for a new component**:
  Create `components/<component-name>.md` and add an entry row to the index table in Section 4.
