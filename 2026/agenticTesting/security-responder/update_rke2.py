import os
import json
import re
import urllib.request
import subprocess
import yaml
from datetime import datetime, timezone
import time
from concurrent.futures import ThreadPoolExecutor

def fetch_url_with_retry(req_or_url, max_retries=5, delay=2):
    for attempt in range(max_retries):
        try:
            if isinstance(req_or_url, str):
                headers = {"User-Agent": "Mozilla/5.0"}
                token = os.environ.get("GITHUB_TOKEN")
                if not token:
                    try:
                        token = subprocess.check_output(["gh", "auth", "token"], stderr=subprocess.DEVNULL).decode().strip()
                    except Exception:
                        pass
                if token and "api.github.com" in req_or_url:
                    headers["Authorization"] = f"Bearer {token}"
                req = urllib.request.Request(req_or_url, headers=headers)
            else:
                req = req_or_url
            with urllib.request.urlopen(req) as resp:
                return resp.read()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            print(f"     Retrying fetch ({attempt+1}/{max_retries}) after error: {e}")
            time.sleep(delay * (attempt + 1))

# Image priority list for CVE ranking
IMAGE_PRIORITY = [
    "rke2-runtime",
    "hardened-kubernetes",
    "hardened-etcd",
    "mirrored-pause",
    "hardened-coredns",
    "klipper-helm",
    "hardened-k8s-metrics-server",
    "hardened-traefik",
    "rke2-cloud-provider",
    "klipper-lb",
    "hardened-dns-node-cache",
    "hardened-calico",
    "hardened-flannel",
    "hardened-snapshot-controller",
    "hardened-cluster-autoscaler",
    "hardened-addon-resizer",
]

MIN_SUPPORTED_MINOR = 34

config_path = "configs/rke2-security/upgrade-responder-response-config.yaml"
tracking_path = os.path.expanduser("~/go/src/github.com/manuelbuil/PoCs/2026/agenticTesting/security-responder/cve-severity-tracking.json")
vex_path = "rancher.openvex.json"

def get_best_image_for_cve(cve_id, images_list):
    best_priority = 9999
    best_img = None
    for img in images_list:
        if img in IMAGE_PRIORITY:
            p = IMAGE_PRIORITY.index(img)
        else:
            p = 9999
        if p < best_priority:
            best_priority = p
            best_img = img
        elif p == best_priority:
            if best_img is None or img < best_img:
                best_img = img
    return best_priority, best_img

def serialize_config_map(response_config):
    json_str = json.dumps(response_config, indent=2)
    indented_json_lines = []
    for line in json_str.splitlines():
        indented_json_lines.append("        " + line)
    
    values_yaml_lines = [
        "configMap:",
        "  responseConfig: |",
    ]
    values_yaml_lines.extend(indented_json_lines)
    
    indented_values_yaml = "\n".join("    " + line for line in values_yaml_lines) + "\n"
    
    yaml_content = f"""---
apiVersion: v1
kind: ConfigMap
metadata:
  name: upgrade-responder-response-config
  namespace: upgraderesponder-rke2-security
data: # yamllint disable-line rule:key-ordering
  values.yaml: |
{indented_values_yaml}"""
    return yaml_content

def version_sort_key(version_name):
    # Parse tag structure: v1.Y.X+rke2rN
    m = re.match(r"^v1\.(\d+)\.(\d+)\+rke2r(\d+)$", version_name)
    if m:
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    else:
        return (0, 0, 0)

GLOBAL_IMAGE_CACHE = {}

def scan_images_parallel(image_refs, vex_path, scan_severity="CRITICAL,HIGH", max_workers=6):
    results = {}
    to_scan = []
    for img in image_refs:
        cache_key = (img, scan_severity)
        if cache_key in GLOBAL_IMAGE_CACHE:
            results[img] = GLOBAL_IMAGE_CACHE[cache_key]
        elif scan_severity == "CRITICAL" and (img, "CRITICAL,HIGH") in GLOBAL_IMAGE_CACHE:
            crit_only = [c for c in GLOBAL_IMAGE_CACHE[(img, "CRITICAL,HIGH")] if c["severity"] == "CRITICAL"]
            results[img] = crit_only
            GLOBAL_IMAGE_CACHE[cache_key] = crit_only
        else:
            to_scan.append(img)
            
    if len(results) > 0:
        print(f"   (Reusing cached scan results for {len(results)}/{len(image_refs)} images)")

    def scan_one(img):
        short_name = img.split('/')[-1].split(':')[0]
        cmd = [
            "trivy", "image", img,
            "--vex", vex_path,
            "--severity", scan_severity,
            "--format", "json",
            "--skip-db-update",
            "--skip-version-check",
            "--scanners", "vuln"
        ]
        max_retries = 5
        for attempt in range(max_retries):
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, check=True)
                trivy_data = json.loads(res.stdout)
                
                cves = []
                seen_cves = set()
                for result_item in trivy_data.get("Results", []):
                    for vuln in result_item.get("Vulnerabilities", []):
                        vuln_id = vuln.get("VulnerabilityID")
                        severity = vuln.get("Severity")
                        if vuln_id and severity in ["CRITICAL", "HIGH"]:
                            if vuln_id not in seen_cves:
                                seen_cves.add(vuln_id)
                                cves.append({
                                    "id": vuln_id,
                                    "severity": severity,
                                    "image": short_name
                                })
                return img, cves
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(1 + attempt * 1.5)
                    continue
                if hasattr(e, 'stderr') and e.stderr:
                    err_msg = str(e) + "\nStderr: " + str(e.stderr).strip()
                    return img, Exception(err_msg)
                return img, e

    if to_scan:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(scan_one, img) for img in to_scan]
            for idx, fut in enumerate(futures):
                img, res = fut.result()
                results[img] = res
                if not isinstance(res, Exception):
                    GLOBAL_IMAGE_CACHE[(img, scan_severity)] = res
                print(f"   [{idx+1}/{len(to_scan)}] Scanned {img}")
                if isinstance(res, Exception):
                    print(f"     WARNING: Failed scanning {img}: {res}")
    return results

def main():
    print("--- STEP 1: Load and Validate Input Files ---")
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config map not found at {config_path}")
    if not os.path.exists(tracking_path):
        raise FileNotFoundError(f"CVE severity tracking not found at {tracking_path}")
        
    # Read response config
    doc = yaml.safe_load(open(config_path))
    inner = yaml.safe_load(doc["data"]["values.yaml"])
    response_config = json.loads(inner["configMap"]["responseConfig"])
    
    # Read CVE severity tracking
    tracking_data = json.load(open(tracking_path))
    
    print(f"Loaded config with {len(response_config['versions'])} existing versions.")
    print(f"Loaded tracking data with {len(tracking_data.get('releases', {}))} releases.")

    # Create backups
    print("Creating backups...")
    with open(config_path + ".bak", "w") as f:
        f.write(open(config_path).read())
    with open(tracking_path + ".bak", "w") as f:
        json.dump(tracking_data, f, indent=2)

    print("\n--- STEP 2 & 3: Fetch and Analyze RKE2 Releases from GitHub ---")
    all_github_releases = {}
    for page in [1, 2]:
        url = f"https://api.github.com/repos/rancher/rke2/releases?per_page=100&page={page}"
        print(f"Fetching GitHub releases page {page}...")
        releases_list = json.loads(fetch_url_with_retry(url).decode())
        for r in releases_list:
            all_github_releases[r["tag_name"]] = r

    print(f"Fetched {len(all_github_releases)} releases from GitHub API.")

    # Find missing releases
    existing_names = {v["name"] for v in response_config["versions"]}
    missing_releases = []
    
    for tag, r in all_github_releases.items():
        m = re.match(r"^v1\.(\d+)\.(\d+)\+rke2r(\d+)$", tag)
        if m:
            minor, patch, rke2r = int(m.group(1)), int(m.group(2)), int(m.group(3))
            # Rules:
            # - Skip EOL Minors: Ignore releases with minor < MIN_SUPPORTED_MINOR
            # - Skip High Patch Versions: Ignore releases with patch > 14
            if minor >= MIN_SUPPORTED_MINOR and patch <= 14:
                if tag not in existing_names:
                    missing_releases.append(r)

    print(f"Identified {len(missing_releases)} missing releases that fit criteria (minor >= {MIN_SUPPORTED_MINOR}, patch <= 14):")
    for r in missing_releases:
        print(f" - {r['tag_name']} (Published: {r['published_at']})")

    # Add missing releases to the configuration
    newly_added_names = set()
    for r in missing_releases:
        tag = r["tag_name"]
        m = re.match(r"^v1\.(\d+)\.(\d+)\+rke2r(\d+)$", tag)
        minor = int(m.group(1))
        
        new_version_entry = {
            "name": tag,
            "releaseDate": r["published_at"],
            "tags": [f"v1.{minor}"],
            "extraInfo": {
                "releaseNotesURL": f"https://github.com/rancher/rke2/releases/tag/{tag.replace('+', '%2B')}"
            }
        }
        response_config["versions"].append(new_version_entry)
        newly_added_names.add(tag)
        print(f"Added {tag} to response config in memory.")

    print("\n--- STEP 4: Build Scan Set and Run CVE Scans ---")
    # Scan set = (all newly added releases) + (all existing non-EOL releases NOT marked frozen)
    scan_set = []
    for v in response_config["versions"]:
        v_name = v["name"]
        m = re.match(r"^v1\.(\d+)\.(\d+)\+rke2r(\d+)$", v_name)
        if m:
            minor = int(m.group(1))
            if minor >= MIN_SUPPORTED_MINOR:
                # Check frozen status in tracking file
                is_frozen = False
                if "releases" in tracking_data and v_name in tracking_data["releases"]:
                    if tracking_data["releases"][v_name].get("frozen", False):
                        is_frozen = True
                
                # If newly added, it is definitely in newly_added_names and not frozen yet
                if v_name in newly_added_names or not is_frozen:
                    scan_set.append(v)

    print(f"Total scan set contains {len(scan_set)} releases.")
    for v in scan_set:
        status = "NEW" if v["name"] in newly_added_names else "RE-SCAN"
        print(f" - {v['name']} ({status})")

    # Ensure OpenVEX file is ready
    if not os.path.exists(vex_path) or os.path.getsize(vex_path) == 0:
        print(f"Downloading Rancher OpenVEX file from GitHub to {vex_path}...")
        gz_url = "https://github.com/rancher/vexhub/raw/refs/heads/main/reports/rancher.openvex.json.gz"
        try:
            compressed_data = fetch_url_with_retry(gz_url)
            import gzip
            with open(vex_path, "wb") as f:
                f.write(gzip.decompress(compressed_data))
        except Exception:
            url = "https://github.com/rancher/vexhub/raw/refs/heads/main/reports/rancher.openvex.json"
            urllib.request.urlretrieve(url, vex_path)
    print(f"Using OpenVEX file at {vex_path} (Size: {os.path.getsize(vex_path)} bytes)")

    # Run scans
    scanned_count = 0
    for v in scan_set:
        v_name = v["name"]
        print(f"\nScanning release: {v_name}...")
        
        # Get release assets info
        r_info = all_github_releases.get(v_name)
        if not r_info:
            # Fetch individually if not in cache
            print(f"Fetch info for {v_name} individually...")
            url = f"https://api.github.com/repos/rancher/rke2/releases/tags/{v_name}"
            r_info = json.loads(fetch_url_with_retry(url).decode())
            all_github_releases[v_name] = r_info

        # Find rke2-images.linux-amd64.txt asset
        asset = None
        for a in r_info.get("assets", []):
            if a["name"] == "rke2-images.linux-amd64.txt":
                asset = a
                break
        
        if not asset:
            print(f"WARNING: Asset rke2-images.linux-amd64.txt not found for {v_name}. Skipping scan.")
            continue
            
        print(f"Found images asset: {asset['name']} (URL: {asset['browser_download_url']})")
        
        # Download images text
        images_text = fetch_url_with_retry(asset["browser_download_url"]).decode('utf-8')
            
        image_refs = [line.strip() for line in images_text.strip().splitlines() if line.strip() and not line.strip().startswith("#")]
        print(f"Release contains {len(image_refs)} images to scan. Scanning concurrently...")
        
        severity_flag = "CRITICAL,HIGH"
        prior_highs = []
        if "releases" in tracking_data and v_name in tracking_data["releases"]:
            entry = tracking_data["releases"][v_name]
            total_prior_cves = len(entry.get("critical", [])) + len(entry.get("high", []))
            if total_prior_cves >= 5:
                severity_flag = "CRITICAL"
                prior_highs = entry.get("high", [])
                print(f"Release {v_name} already has {total_prior_cves} CVEs. Optimizing scan to look ONLY for CRITICAL CVEs.")
        
        # Concurrently scan images
        scan_results = scan_images_parallel(image_refs, vex_path, scan_severity=severity_flag, max_workers=6)
        
        cve_severity = {} # cve_id -> severity
        cve_images = {}   # cve_id -> list of image short names
        
        for img, res in scan_results.items():
            if isinstance(res, list):
                for item in res:
                    cve_id = item["id"]
                    severity = item["severity"]
                    short_name = item["image"]
                    cve_severity[cve_id] = severity
                    if cve_id not in cve_images:
                        cve_images[cve_id] = []
                    cve_images[cve_id].append(short_name)

        # Post-process scanned CVEs
        critical_list = []
        high_list = []
        for cve_id, severity in cve_severity.items():
            priority, best_img = get_best_image_for_cve(cve_id, cve_images[cve_id])
            entry = {"id": cve_id, "image": best_img, "priority": priority}
            if severity == "CRITICAL":
                critical_list.append(entry)
            elif severity == "HIGH":
                high_list.append(entry)
                
        # Sort lists: priority index ascending, then CVE ID ascending
        critical_list.sort(key=lambda x: (x["priority"], x["id"]))
        high_list.sort(key=lambda x: (x["priority"], x["id"]))
        
        # Prepare for severity tracking save (remove temporary priority field)
        save_critical = [{"id": x["id"], "image": x["image"]} for x in critical_list]
        if severity_flag == "CRITICAL":
            save_high = prior_highs
            for h in prior_highs:
                best_img = h["image"]
                if best_img in IMAGE_PRIORITY:
                    priority = IMAGE_PRIORITY.index(best_img)
                else:
                    priority = 9999
                high_list.append({"id": h["id"], "image": best_img, "priority": priority})
            high_list.sort(key=lambda x: (x["priority"], x["id"]))
        else:
            save_high = [{"id": x["id"], "image": x["image"]} for x in high_list]
            
        is_frozen = len(save_critical) >= 5
        
        # Update tracking file entry in memory
        tracking_data["releases"][v_name] = {
            "scannedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "critical": save_critical,
            "high": save_high,
            "frozen": is_frozen
        }
        
        # Prepare cves string for response config file
        ordered_cves = [x["id"] for x in critical_list]
        for x in high_list:
            if len(ordered_cves) >= 5:
                break
            if x["id"] not in ordered_cves:
                ordered_cves.append(x["id"])
            
        cves_str = ",".join(ordered_cves)
        if cves_str:
            v["extraInfo"]["cves"] = cves_str
            print(f"Updated {v_name} cves to: {cves_str}")
        else:
            if "cves" in v["extraInfo"]:
                del v["extraInfo"]["cves"]
            print(f"No CRITICAL or HIGH CVEs found for {v_name}.")
            
        scanned_count += 1
        
        # Progressively save tracking file to prevent loss
        tracking_data["lastUpdated"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with open(tracking_path, "w") as f:
            json.dump(tracking_data, f, indent=2)

    print(f"\nFinished scanning. Successfully scanned/updated {scanned_count} releases.")

    print("\n--- STEP 5: Sort and Assign 'Latest' Tag ---")
    # Sort the versions list in descending order
    response_config["versions"].sort(key=lambda x: version_sort_key(x["name"]), reverse=True)
    
    # Identify the highest version entry
    latest_release = response_config["versions"][0]
    print(f"Highest version in configuration is: {latest_release['name']}")
    
    # Adjust tags: Exactly one release is tagged as "latest"
    for v in response_config["versions"]:
        v_name = v["name"]
        m = re.match(r"^v1\.(\d+)\.(\d+)\+rke2r(\d+)$", v_name)
        minor = int(m.group(1))
        
        # Rebuild tags
        if v == latest_release:
            v["tags"] = ["latest", f"v1.{minor}"]
            print(f"Tagged {v_name} with: {v['tags']}")
        else:
            v["tags"] = [f"v1.{minor}"]

    # Save the response config file
    print(f"Saving updated response config to {config_path}...")
    updated_yaml = serialize_config_map(response_config)
    with open(config_path, "w") as f:
        f.write(updated_yaml)

    print("\n--- TASK FINISHED SUCCESSFULLY ---")

if __name__ == "__main__":
    main()
