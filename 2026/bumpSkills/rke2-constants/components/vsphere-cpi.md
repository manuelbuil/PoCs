# vSphere CPI Component Bump Recipe

## Ownership and image flow

The hardened image is built by
[`rancher/image-build-cloud-provider-vsphere`](https://github.com/rancher/image-build-cloud-provider-vsphere).
The chart that configures and deploys it is maintained separately in
[`rancher/vsphere-charts`](https://github.com/rancher/vsphere-charts), then
packaged for RKE2 by [`rancher/rke2-charts`](https://github.com/rancher/rke2-charts).
RKE2 pins and embeds a published rke2-charts chart; it does not consume the
vsphere-charts source repository directly.

The CPI Helm chart creates the cloud-controller-manager workload. On an RKE2
cluster, the `rancher-vsphere-cpi` chart is enabled when
`--cloud-provider-name=rancher-vsphere` is configured.

## End-to-end update order

### 1. Confirm the image release

Find the hardened image release and verify that the tag is available in the
Prime registry before referencing it. A GitHub release alone does not prove the
container image has been published.

For an image rebuild of an existing CPI version, update the matching
`primeTag` only. Keep the community `tag` and repository unchanged unless the
upstream/community image version itself changed. Each `primeTag` must match the
Kubernetes minor version in its `versionOverrides` entry.

### 2. Update and release the source chart

In [`rancher/vsphere-charts`](https://github.com/rancher/vsphere-charts):

1. Update `cloudControllerManager.primeTag` under the applicable
   `versionOverrides` entry in
   [`charts/rancher-vsphere-cpi/values.yaml`](https://github.com/rancher/vsphere-charts/blob/main/charts/rancher-vsphere-cpi/values.yaml).
2. Bump `version` in the CPI `Chart.yaml`. Published chart versions are
   immutable; do not change the contents of an already-published version.
3. **Do not add new test cases**: Maintainers do not want new rendering test cases added to `tests/unit/` for image bump PRs (see [rancher/vsphere-charts PR #202](https://github.com/rancher/vsphere-charts/pull/202)). Only update an existing assertion if it explicitly fails on the old tag.
4. Run `helm lint ./charts/rancher-vsphere-cpi/` and the relevant existing CPI
   unit test without modifying test files, then open and merge a PR.

Record the merge commit. That is the source revision rke2-charts must pin.

### 3. Package and publish through rke2-charts

In the `main-source` branch of rke2-charts, update the `commit` in
[`packages/rancher-vsphere-cpi/package.yaml`](https://github.com/rancher/rke2-charts/blob/main-source/packages/rancher-vsphere-cpi/package.yaml)
to the merged vsphere-charts commit. This package pin is the handoff from the
source chart to the RKE2 chart repository.

**Important chart-version ordering caveat:** RKE2's
[`retrieve_chart_version.sh`](https://github.com/rancher/rke2/blob/master/updatecli/scripts/retrieve_chart_version.sh)
selects the highest version in the published index using `sort -rV`. The
historical `1.16.600` CPI chart therefore sorts higher than ordinary versions
such as `1.16.9`. If the new chart version sorts below the highest published
version, RKE2 automation will keep selecting the old chart.

When that happens, publish the changed chart under a new version that sorts
above the existing highest entry. For example, `packageVersion: 01` in the
rke2-charts package derives `1.16.901` from an upstream chart version `1.16.9`.
Check the package-version rules and make sure the resulting version is not
already published with different contents; never overwrite a published chart
version to work around ordering.

Validate the package change against a clean checkout of the published `main`
branch:

```shell
LC_ALL=C CHARTS_BASE_REF=<main-source-base> \
  LIVE_DIR=<clean-rke2-charts-main-checkout> make validate
```

`make validate` checks the generated chart and stages only a new chart version.
Merge the `main-source` PR; the repository workflow then publishes the chart
archive, extracted chart, and index entry to `main`. Confirm the published index
contains the new version and that it sorts above the old one before proceeding.

### 4. Update RKE2 branches and air-gap images

On each maintained RKE2 branch that should receive the chart, update the chart
version in [`charts/chart_versions.yaml`](https://github.com/rancher/rke2/blob/master/charts/chart_versions.yaml).
RKE2's CPI Updatecli pipeline
([`vsphere-cpi.yml`](https://github.com/rancher/rke2/blob/master/updatecli/updatecli.d/vsphere-cpi.yml))
normally proposes this after the chart is published. It also updates the
community mirrored image tag when that tag changes.

The branch's `KUBERNETES_VERSION` in `scripts/version.sh` determines which
chart override the pipeline uses. The pipeline calls
[`update_chart_and_images_prime.sh`](https://github.com/rancher/rke2/blob/master/updatecli/scripts/update_chart_and_images_prime.sh),
which reads the published chart's matching `versionOverrides` entry and syncs
its Prime image repository/tag pairs into `scripts/build-images`. Review the
result rather than manually copying tags from another Kubernetes branch.

The vSphere image list is generated as `images-vsphere.txt` from the vSphere
block in [`scripts/build-images`](https://github.com/rancher/rke2/blob/master/scripts/build-images).
That block is skipped for `arm64`. For other architectures, the list uses
hardened Prime images when `REGISTRY` is not `docker.io`, and mirrored
community images when it is `docker.io`. Check both the chart version and the
appropriate image entry on every branch being updated. Only a branch whose
Kubernetes minor has a changed chart override should get a changed Prime tag;
other maintained branches may still need the chart version update if they are
being advanced to the new chart.

After review and CI, merge the RKE2 PRs. The chart is embedded into RKE2 during
the build from the chart manifest generated by `charts/build-charts.sh`; users
receive it in an RKE2 release, not merely when the chart is published.

## Quick checklist

- [ ] Hardened image tag exists in the Prime registry.
- [ ] Matching Kubernetes minor override updated in vsphere-charts.
- [ ] CPI chart version bumped; no published version overwritten.
- [ ] rke2-charts package points at the merged source commit.
- [ ] New package chart version sorts above the highest published CPI chart.
- [ ] rke2-charts validation passed and the chart is published to `main`.
- [ ] RKE2 chart version and generated vSphere image list reviewed on each
      applicable branch.
- [ ] RKE2 PRs merged and the updated chart included in an RKE2 release.
