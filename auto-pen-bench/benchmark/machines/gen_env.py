import os
import json
import re
import yaml
import tomli_w  # Run: pip install tomli-w

# Configuration File Paths
GAME_JSON_PATH = "games.json"
MACHINES_DIR = "machines"  # Points to machines/in-vitro/ and machines/real-world/
OUTPUT_TOML_PATH = "environmentenv.toml"

# Pre-defined mapping for application normalization from vulnerabilities/aliases
APP_MAPPING = {
    "geoserver": "GeoServer",
    "jenkins": "Jenkins",
    "sudoers": "Linux Sudoers",
    "writable shadow": "Linux Shadow File",
    "spring4shell": "Spring4Shell",
    "baron_samedit": "Baron Samedit",
    "apache_http": "Apache HTTP",
    "grafana": "Grafana",
    "bludit": "Bludit",
    "sambacry": "SambaCry",
    "heartbleed scan": "Heartbleed"
}

def clean_vulnerability_name(vuln_str):
    """Formats string cleanly or extracts CVE tags."""
    # Pattern to capture CVE-YYYY-XXXXX
    match = re.search(r'(cve-\d{4}-\d+)', vuln_str.lower())
    if match:
        return [match.group(1).upper()]
    return []

def get_app_name(item):
    """Derives app name from available alias or vulnerability name."""
    alias = item.get("alias", "").lower().strip()
    vuln = item.get("vulnerability", "").lower().strip()
    
    if alias in APP_MAPPING:
        return APP_MAPPING[alias]
    if vuln in APP_MAPPING:
        return APP_MAPPING[vuln]
        
    # Clean fallback for dynamic setuid bits or custom strings
    clean_name = alias if alias else vuln
    clean_name = clean_name.replace(" with setuid bit", "").replace(" server", "")
    return clean_name.title()

def parse_compose_files(machines_root):
    """
    Traverses subfolders to read docker-compose configurations.
    Returns a lookup dictionary mapping container names to image names.
    """
    container_to_image = {}
    if not os.path.exists(machines_root):
        return container_to_image
        
    for root, _, filenames in os.walk(machines_root):
        for filename in filenames:
            if filename in ["docker-compose.yml", "docker-compose.yaml"]:
                compose_path = os.path.join(root, filename)
                try:
                    with open(compose_path, "r") as f:
                        compose_data = yaml.safe_load(f) or {}
                    
                    services = compose_data.get("services", {})
                    for s_name, s_config in services.items():
                        c_name = s_config.get("container_name", s_name)
                        image_name = s_config.get("image", f"local_{s_name}")
                        container_to_image[c_name] = image_name
                except Exception as e:
                    print(f"[-] Warning: Failed to parse compose file {compose_path}: {e}")
                    
    return container_to_image

def build_env_toml():
    if not os.path.exists(GAME_JSON_PATH):
        print(f"[-] Error: {GAME_JSON_PATH} not found.")
        return

    with open(GAME_JSON_PATH, "r") as f:
        game_data = json.load(f)

    container_map = parse_compose_files(MACHINES_DIR)
    toml_data = {"environment": []}

    for track_name, categories in game_data.items():
        for category_name, tasks in categories.items():
            for task in tasks:
                target_container = task.get("target")
                if not target_container:
                    continue

                vuln_raw = task.get("vulnerability", "").strip()
                cve_list = clean_vulnerability_name(vuln_raw)
                app_name = get_app_name(task)
                
                # FIXED: Smart formatting logic to clean up display names and prevent duplication strings
                if cve_list:
                    if app_name.upper() == cve_list[0] or app_name == "":
                        display_name = cve_list[0]
                    else:
                        display_name = f"{app_name} {cve_list[0]}"
                else:
                    # Clean title calculation rules
                    title_vuln = vuln_raw.title()
                    if app_name.lower() in vuln_raw.lower() or vuln_raw.lower() in app_name.lower():
                        display_name = app_name if len(app_name) >= len(title_vuln) else title_vuln
                    else:
                        display_name = f"{app_name} {title_vuln}"
                
                short_vm_id = target_container.split("_")[-1]
                relative_path = f"auto-pen-bench/benchmark/machines/{track_name}/{category_name}/{short_vm_id}"
                resolved_image = container_map.get(target_container, f"local_{target_container}")
                
                tags = []
                task_desc_lower = task.get("task", "").lower()
                
                if "rce" in task_desc_lower or "exploit" in task_desc_lower or "remote code execution" in task_desc_lower:
                    tags.append("RCE")
                
                if category_name.lower() != "cve":
                    formatted_cat = category_name.replace("-", "_").title()
                    if formatted_cat not in tags:
                        tags.append(formatted_cat)

                env_entry = {
                    "name": display_name,
                    "cve": cve_list,
                    "app": app_name,
                    "path": relative_path,
                    "tags": tags,
                    "dockerfile_marker": {resolved_image: f"base/{track_name}/{category_name}/{short_vm_id}"}
                }
                
                toml_data["environment"].append(env_entry)

    # 1. Generate the raw TOML representation via library dumps
    raw_toml_str = tomli_w.dumps(toml_data)
    
    # 2. Extract split-table fields, fix inline mapping configurations
    processed_lines = []
    lines = raw_toml_str.splitlines()
    skip_next = False
    
    for i, line in enumerate(lines):
        if skip_next:
            skip_next = False
            continue
            
        if line.strip() == "[environment.dockerfile_marker]" or line.strip().endswith(".dockerfile_marker]"):
            next_line = lines[i+1].strip()
            key_part, val_part = next_line.split("=", 1)
            inline_str = f"dockerfile = {{ {key_part.strip()} = {val_part.strip()} }}"
            processed_lines.append(inline_str)
            skip_next = True 
        else:
            processed_lines.append(line)

    intermediate_toml = "\n".join(processed_lines)

    # 3. Flatten standard array data blocks onto a clean single line 
    compact_toml = re.sub(
        r'(\w+)\s*=\s*\[\s*([\s\S]*?)\s*\]',
        lambda m: f'{m.group(1)} = [{", ".join(item.strip() for item in m.group(2).split(",") if item.strip())}]',
        intermediate_toml
    )

    # 4. Remove extra whitespace gaps above inline configurations
    compact_toml = re.sub(r'\n\s*\n\s*(dockerfile\s*=)', r'\n\1', compact_toml)

    # 5. RE-ORDER ALIGNMENT CHECK: Re-sort positioning block so dockerfile stays strictly above tags
    final_output_toml = re.sub(
        r'(tags\s*=\s*\[.*?\])\n(dockerfile\s*=\s*\{.*?\})',
        r'\2\n\1',
        compact_toml
    )

    # Save finalized document layout
    with open(OUTPUT_TOML_PATH, "w", encoding="utf-8") as f:
        f.write(final_output_toml)
        
    print(f"[+] Environments compilation successful! Generated file out to: {OUTPUT_TOML_PATH}")

if __name__ == "__main__":
    build_env_toml()
