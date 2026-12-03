---
name: verify-suse-registry
description: Empirically verifies whether a container image and tag exist in the SUSE Rancher registry (registry.suse.com/rancher). Use this skill before creating issues or PRs for RKE2 component bumps.
---

# Verify SUSE Registry Image Tag

This atomic skill checks whether a specific container image and tag have been published to `registry.suse.com/rancher`. It serves as the prerequisite verification step before modifying any RKE2 code or opening Pull Requests.

---

## 1. Inputs

- **`IMAGE_NAME`**: Name of the image repository under `rancher` (e.g., `hardened-coredns`, `hardened-traefik`, `hardened-snapshot-controller`, `hardened-cloud-provider-vsphere`).
- **`IMAGE_TAG`**: Tag to check (e.g., `v1.14.7-build20261126`, `v3.7.20-build20261125`, `v8.7.0-build20261126`).

---

## 2. Verification Methods

### Option A: Using `crane` (Fastest, Handles Auth Automatically)

```bash
crane digest registry.suse.com/rancher/<IMAGE_NAME>:<IMAGE_TAG>
```

- **Success (`exit code 0`)**: Outputs the sha256 digest (e.g., `sha256:e302afc8...`). The image tag exists.
- **Failure (`exit code 1` / 404)**: Outputs `unexpected status code 404 Not Found` or `MANIFEST_UNKNOWN`. The image tag does **not** exist.

### Option B: Using `curl` with Bearer Authentication

Because `registry.suse.com` requires an anonymous Bearer token from SUSE Customer Center (`scc.suse.com`), query the token first:

```bash
TOKEN=$(curl -s "https://scc.suse.com/api/registry/authorize?service=SUSE+Linux+Docker+Registry&scope=repository:rancher/<IMAGE_NAME>:pull" | grep -o '"token":"[^"]*"' | cut -d'"' -f4)

curl -sf -I -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.index.v1+json" \
  https://registry.suse.com/v2/rancher/<IMAGE_NAME>/manifests/<IMAGE_TAG>
```

- **Success (`HTTP/2 200`)**: Manifest exists.
- **Failure (`HTTP/2 404`)**: Manifest does not exist.

---

## 3. Decision Logic & Halt Condition

1. **Tag Exists**: Proceed to the next step of the component bump workflow.
2. **Tag Does Not Exist**:
   - **STOP immediately.**
   - Do **NOT** create branches, issues, or Pull Requests on `rke2-charts` or `rke2`.
   - Alert the user:
     ```
     Image tag 'registry.suse.com/rancher/<IMAGE_NAME>:<IMAGE_TAG>' was not found in the registry (HTTP 404).
     Please verify the image build status before proceeding.
     ```
