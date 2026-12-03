#!/usr/bin/env python3
"""
parse_vexscan.py - Parses RKE2 VEX scan reports (HTML or JSON) to detect
container images with staleness status 'NEEDS UPDATE' and maps them to
their corresponding RKE2 component recipes.
"""

import sys
import os
import re
import json
import urllib.request
import argparse

IMAGE_TO_COMPONENT = {
    # vSphere CPI
    "hardened-cloud-provider-vsphere": "vsphere-cpi",
    "mirrored-cloud-provider-vsphere": "vsphere-cpi",
    # vSphere CSI
    "hardened-vsphere-csi-driver": "vsphere-csi",
    "hardened-vsphere-csi-syncer": "vsphere-csi",
    "hardened-csi-node-driver-registrar": "vsphere-csi",
    "hardened-csi-resizer": "vsphere-csi",
    "hardened-livenessprobe": "vsphere-csi",
    "hardened-csi-attacher": "vsphere-csi",
    "hardened-csi-provisioner": "vsphere-csi",
    "hardened-csi-snapshotter": "vsphere-csi",
    # Snapshot Controller
    "hardened-snapshot-controller": "snapshot-controller",
    # Traefik
    "hardened-traefik": "traefik",
    # CoreDNS
    "hardened-coredns": "coredns",
    "hardened-dns-node-cache": "coredns",
    "hardened-cluster-autoscaler": "coredns",
    # Metrics Server
    "hardened-k8s-metrics-server": "metrics-server",
    "hardened-addon-resizer": "metrics-server",
    # Flannel & Canal
    "hardened-flannel": "flannel",
    "hardened-calico": "canal",
    # Standalone Calico
    "hardened-calico-calico": "calico",
    "hardened-calico-node": "calico",
    "hardened-calico-operator": "calico",
    "hardened-calico-envoy-gateway": "calico",
    "hardened-calico-envoy-proxy": "calico",
    "hardened-calico-envoy-ratelimit": "calico",
    "hardened-calico-third-party-cni-plugins": "calico",
    "hardened-calico-whisker": "calico",
    # Multus & Whereabouts
    "hardened-multus-cni": "multus",
    "hardened-multus-thick": "multus",
    "hardened-multus-dynamic-networks-controller": "multus",
    "hardened-whereabouts": "whereabouts",
    # Ingress NGINX
    "kube-webhook-certgen": "ingress-nginx",
    "nginx-ingress-controller": "ingress-nginx",
    # Security Responder
    "rke2-security-responder": "security-responder",
    # Harvester
    "harvester-cloud-provider": "harvester",
    "harvester-csi-driver": "harvester",
    "mirrored-kube-vip-kube-vip-iptables": "harvester",
    # Cilium
    "hardened-cilium": "cilium",
    "hardened-cilium-operator": "cilium",
    # Shared CNI Plugins
    "hardened-cni-plugins": "cni-plugins",
    # Core RKE2 binary variables
    "rke2-cloud-provider": "rke2-cloud-provider",
    "hardened-etcd": "etcd",
    "klipper-helm": "klipper-helm",
    "klipper-lb": "klipper-lb",
    "hardened-kubernetes": "kubernetes",
}

def fetch_content(source: str) -> str:
    """Fetches text content from a local file or HTTP(S) URL."""
    if os.path.exists(source):
        with open(source, "r", encoding="utf-8") as f:
            return f.read()
    elif source.startswith("http://") or source.startswith("https://"):
        req = urllib.request.Request(source, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as resp:
            return resp.read().decode("utf-8")
    else:
        raise FileNotFoundError(f"Source not found: {source}")

def parse_html(html: str):
    """Parses HTML table for image staleness."""
    row_pattern = re.compile(
        r'<td>(?:<a[^>]*>)?<code>([^<]+)</code>(?:</a>)?</td>\s*'
        r'<td class="mono nowrap">([^&]+)&#8594;\s*([^<]+)</td>\s*'
        r'<td><span class="staleness-status[^\"]*">([^<]+)</span>'
    )
    matches = row_pattern.findall(html)
    items = []
    for img, old_tag, new_tag, status in matches:
        items.append({
            "image": img.strip(),
            "current_tag": old_tag.strip(),
            "target_tag": new_tag.strip(),
            "status": status.strip()
        })
    return items

def parse_json(raw_json: str):
    """Parses JSON scan report staleness images."""
    data = json.loads(raw_json)
    staleness = data.get("staleness", {})
    images = staleness.get("images", [])
    items = []
    for item in images:
        status = item.get("status", "")
        # normalize status representation
        if status == "NEEDS_UPDATE":
            status = "NEEDS UPDATE"
        elif status == "UP_TO_DATE":
            status = "UP TO DATE"
        items.append({
            "image": item.get("image_name"),
            "current_tag": item.get("current_tag"),
            "target_tag": item.get("latest_tag"),
            "status": status
        })
    return items

def analyze_scan(source: str):
    raw_content = fetch_content(source)
    # Check if JSON or HTML
    try:
        items = parse_json(raw_content)
    except (json.JSONDecodeError, ValueError):
        items = parse_html(raw_content)

    needs_update = []
    up_to_date = []
    unknown = []

    components_to_bump = {}

    for item in items:
        status = item.get("status")
        img = item.get("image")
        component = IMAGE_TO_COMPONENT.get(img, "unknown")
        item["component"] = component

        if status == "NEEDS UPDATE":
            needs_update.append(item)
            if component not in components_to_bump:
                components_to_bump[component] = []
            components_to_bump[component].append(item)
        elif status == "UP TO DATE":
            up_to_date.append(item)
        else:
            unknown.append(item)

    return {
        "source": source,
        "total_scanned": len(items),
        "needs_update_count": len(needs_update),
        "up_to_date_count": len(up_to_date),
        "unknown_count": len(unknown),
        "needs_update": needs_update,
        "components_to_bump": components_to_bump
    }

def main():
    parser = argparse.ArgumentParser(description="Parse RKE2 VEX scan report")
    parser.add_argument("source", help="URL or file path to scan report (HTML or JSON)")
    parser.add_argument("--json", action="store_true", help="Output summary in JSON format")
    args = parser.parse_args()

    try:
        report = analyze_scan(args.source)
    except Exception as e:
        print(f"Error parsing scan report: {e}", file=sys.stderr)
        sys.exit(1)

    if args.json:
        print(json.dumps(report, indent=2))
        return

    print("=" * 70)
    print(" RKE2 VEXSCAN STALENESS REPORT")
    print("=" * 70)
    print(f"Source: {report['source']}")
    print(f"Total images scanned: {report['total_scanned']}")
    print(f"Needs update:         {report['needs_update_count']}")
    print(f"Up to date:           {report['up_to_date_count']}")
    print(f"Unknown / skipped:    {report['unknown_count']}")
    print("-" * 70)

    if not report["needs_update"]:
        print("All container images are UP TO DATE!")
        return

    print("COMPONENTS REQUIRING BUMP:")
    print("-" * 70)
    for comp, images in sorted(report["components_to_bump"].items()):
        print(f"\n▶ Component: {comp.upper()}")
        for img_info in images:
            print(f"  • {img_info['image']}: {img_info['current_tag']} -> {img_info['target_tag']}")

    print("\n" + "=" * 70)

if __name__ == "__main__":
    main()
