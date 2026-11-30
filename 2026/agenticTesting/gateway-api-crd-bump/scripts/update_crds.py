#!/usr/bin/env python3
"""
Helper script to fetch and process Gateway API CRDs for K3s and RKE2 charts.

Usage for K3s:
  python3 update_crds.py --version v1.6.3 --charts-dir /path/to/k3s-charts --target gateway-api-crd
  python3 update_crds.py --version v1.6.3 --charts-dir /path/to/k3s-charts --target traefik-1.34-1.36

Usage for RKE2:
  python3 update_crds.py --version v1.6.3 --charts-dir /path/to/rke2-charts --target rke2-gateway-api-crd
  python3 update_crds.py --version v1.6.3 --charts-dir /path/to/rke2-charts --target rke2-traefik-1.34-1.36
"""

import argparse
import os
import re
import sys
import urllib.request
import yaml


def fetch_url(url: str) -> str:
    print(f"Fetching {url}...")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp:
        return resp.read().decode("utf-8")


def add_keep_annotation(yaml_text: str) -> str:
    """
    Inserts 'helm.sh/resource-policy: keep' into the metadata.annotations of a CRD YAML string
    while preserving existing formatting and comments.
    """
    lines = yaml_text.splitlines()
    out = []
    in_metadata = False
    in_annotations = False
    added = False
    annotations_indent = 4

    for line in lines:
        if line.startswith("metadata:"):
            in_metadata = True
            out.append(line)
            continue

        if in_metadata:
            m_annot = re.match(r"^(\s+)annotations:\s*$", line)
            if m_annot:
                in_annotations = True
                annotations_indent = len(m_annot.group(1)) + 2
                out.append(line)
                continue

            if line and not line.startswith(" ") and not line.startswith("#"):
                in_metadata = False
                in_annotations = False

            if in_annotations:
                if "helm.sh/resource-policy" in line:
                    added = True
                current_indent = len(line) - len(line.lstrip(" "))
                if line.strip() and not line.strip().startswith("#") and current_indent < annotations_indent:
                    if not added:
                        out.append(f"{' ' * annotations_indent}helm.sh/resource-policy: keep")
                        added = True
                    in_annotations = False

        out.append(line)

    if in_metadata and in_annotations and not added:
        out.append(f"{' ' * annotations_indent}helm.sh/resource-policy: keep")
        added = True
    elif in_metadata and not in_annotations and not added:
        new_out = []
        for line in out:
            new_out.append(line)
            if line.startswith("metadata:"):
                new_out.append("  annotations:")
                new_out.append("    helm.sh/resource-policy: keep")
                added = True
        out = new_out

    return "\n".join(out)


def parse_documents(bundle_text: str):
    """
    Splits multi-document YAML into individual raw documents.
    """
    parts = re.split(r"\n---\s*\n", bundle_text)
    docs = []
    for p in parts:
        stripped = p.strip()
        if not stripped:
            continue
        docs.append(stripped)
    return docs


def update_standalone_gateway_crd(charts_dir: str, pkg_name: str, version: str, default_pkg_ver: str):
    semver = version.lstrip("v")
    v_version = f"v{semver}"
    base_pkg = os.path.join(charts_dir, "packages", pkg_name)
    if not os.path.isdir(base_pkg):
        print(f"Error: {base_pkg} directory does not exist!", file=sys.stderr)
        sys.exit(1)

    std_url = f"https://github.com/kubernetes-sigs/gateway-api/releases/download/{v_version}/standard-install.yaml"
    exp_url = f"https://github.com/kubernetes-sigs/gateway-api/releases/download/{v_version}/experimental-install.yaml"

    std_raw = fetch_url(std_url)
    exp_raw = fetch_url(exp_url)

    std_docs = parse_documents(std_raw)
    exp_docs = parse_documents(exp_raw)

    crdfiles_dir = os.path.join(base_pkg, "charts", "crdfiles")
    expcrds_dir = os.path.join(base_pkg, "charts", "experimentalcrds")
    os.makedirs(crdfiles_dir, exist_ok=True)
    os.makedirs(expcrds_dir, exist_ok=True)

    # Clean existing CRDs
    for f in os.listdir(crdfiles_dir):
        if f.endswith(".yaml"):
            os.remove(os.path.join(crdfiles_dir, f))
    for f in os.listdir(expcrds_dir):
        if f.endswith(".yaml"):
            os.remove(os.path.join(expcrds_dir, f))

    standard_crd_names = set()
    vap_docs = []

    # Process Standard CRDs
    for doc in std_docs:
        lines = doc.splitlines()
        header_file = None
        for l in lines:
            m = re.match(r"^#\s*config/crd/standard/(gateway\.networking\.[^/\s]+\.yaml)", l)
            if m:
                header_file = m.group(1)
                break

        if "kind: CustomResourceDefinition" in doc:
            if not header_file:
                m_name = re.search(r"^\s+name:\s*([^\s]+)", doc, re.MULTILINE)
                if m_name:
                    header_file = f"{m_name.group(1)}.yaml"
                else:
                    continue

            filename = header_file
            standard_crd_names.add(filename)
            doc_with_keep = add_keep_annotation(doc)
            target_path = os.path.join(crdfiles_dir, filename)
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(f"{doc_with_keep}\n")
            print(f"Wrote standard CRD: {filename}")

        elif "kind: ValidatingAdmissionPolicy" in doc or "kind: ValidatingAdmissionPolicyBinding" in doc:
            vap_docs.append(doc)

    # Process Experimental CRDs (only those not in standard)
    for doc in exp_docs:
        lines = doc.splitlines()
        header_file = None
        for l in lines:
            m = re.match(r"^#\s*config/crd/experimental/(gateway\.networking\.[^/\s]+\.yaml)", l)
            if m:
                header_file = m.group(1)
                break

        if "kind: CustomResourceDefinition" in doc:
            if not header_file:
                m_name = re.search(r"^\s+name:\s*([^\s]+)", doc, re.MULTILINE)
                if m_name:
                    header_file = f"{m_name.group(1)}.yaml"
                else:
                    continue

            filename = header_file
            if filename in standard_crd_names:
                continue

            target_path = os.path.join(expcrds_dir, filename)
            with open(target_path, "w", encoding="utf-8") as f:
                f.write(f"{doc}\n")
            print(f"Wrote experimental CRD: {filename}")

    # Write safe-upgrades.yaml
    safe_upgrades_path = os.path.join(base_pkg, "charts", "templates", "safe-upgrades.yaml")
    if vap_docs:
        with open(safe_upgrades_path, "w", encoding="utf-8") as f:
            content = "\n---\n".join(vap_docs) + "\n"
            if not content.startswith("#"):
                content = "#\n# config/crd/standard/gateway.networking.k8s.io_vap_safeupgrades.yaml\n#\n" + content
            f.write(content)
        print("Updated safe-upgrades.yaml")

    # Update Chart.yaml
    chart_yaml_path = os.path.join(base_pkg, "charts", "Chart.yaml")
    with open(chart_yaml_path, "r", encoding="utf-8") as f:
        chart_data = yaml.safe_load(f)
    chart_data["appVersion"] = v_version
    chart_data["version"] = semver
    with open(chart_yaml_path, "w", encoding="utf-8") as f:
        yaml.dump(chart_data, f, sort_keys=False)
    print(f"Updated Chart.yaml: version={semver}, appVersion={v_version}")

    # Update package.yaml
    package_yaml_path = os.path.join(base_pkg, "package.yaml")
    with open(package_yaml_path, "w", encoding="utf-8") as f:
        f.write(f"url: local\npackageVersion: {default_pkg_ver}\n")
    print(f"Updated package.yaml: packageVersion={default_pkg_ver}")


def update_legacy_traefik_gateway(charts_dir: str, pkg_name: str, version: str):
    semver = version.lstrip("v")
    v_version = f"v{semver}"
    base_pkg = os.path.join(charts_dir, "packages", pkg_name)
    if not os.path.isdir(base_pkg):
        print(f"Error: {base_pkg} directory does not exist!", file=sys.stderr)
        sys.exit(1)

    std_url = f"https://github.com/kubernetes-sigs/gateway-api/releases/download/{v_version}/standard-install.yaml"
    std_raw = fetch_url(std_url)
    std_docs = parse_documents(std_raw)

    processed_docs = []
    for doc in std_docs:
        if "kind: CustomResourceDefinition" in doc:
            doc = add_keep_annotation(doc)
        processed_docs.append(doc)

    out_file = os.path.join(base_pkg, "charts-crd", "templates", "gateway-standard-install.yaml")
    if not os.path.exists(os.path.dirname(out_file)):
        print(f"Error: {out_file} not found. Run 'PACKAGE={pkg_name} make prepare' first!", file=sys.stderr)
        sys.exit(1)

    with open(out_file, "w", encoding="utf-8") as f:
        f.write("\n---\n".join(processed_docs) + "\n")
    print(f"Updated {out_file}")

    # Increment packageVersion in package.yaml
    package_yaml_path = os.path.join(base_pkg, "package.yaml")
    with open(package_yaml_path, "r", encoding="utf-8") as f:
        content = f.read()

    m = re.search(r"^packageVersion:\s*(\S+)", content, re.MULTILINE)
    if m:
        val_str = m.group(1).strip("\"'")
        is_two_digit = len(val_str) == 2 and val_str.isdigit()
        new_val = int(val_str) + 1
        new_val_str = f"{new_val:02d}" if is_two_digit else str(new_val)
        content = re.sub(r"^packageVersion:\s*\S+", f"packageVersion: {new_val_str}", content, flags=re.MULTILINE)
        with open(package_yaml_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Incremented {package_yaml_path} packageVersion to {new_val_str}")
    else:
        print(f"Warning: could not find packageVersion in {package_yaml_path}")


def main():
    parser = argparse.ArgumentParser(description="Update Gateway API CRDs for K3s and RKE2 charts")
    parser.add_argument("--version", required=True, help="Gateway API version tag (e.g. v1.6.3)")
    parser.add_argument("--charts-dir", "--k3s-charts", "--rke2-charts", dest="charts_dir", required=True, help="Path to charts repository (k3s-charts or rke2-charts)")
    parser.add_argument("--target", choices=["gateway-api-crd", "traefik-1.34-1.36", "rke2-gateway-api-crd", "rke2-traefik-1.34-1.36"], required=True, help="Target package to update")

    args = parser.parse_args()
    if args.target == "gateway-api-crd":
        update_standalone_gateway_crd(args.charts_dir, "gateway-api-crd", args.version, default_pkg_ver="1")
    elif args.target == "rke2-gateway-api-crd":
        update_standalone_gateway_crd(args.charts_dir, "rke2-gateway-api-crd", args.version, default_pkg_ver="00")
    elif args.target in ("traefik-1.34-1.36", "rke2-traefik-1.34-1.36"):
        update_legacy_traefik_gateway(args.charts_dir, args.target, args.version)


if __name__ == "__main__":
    main()
