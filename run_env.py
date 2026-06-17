import os
import subprocess
import yaml
import tempfile
import argparse
import json
import re
import socket
import sys
import psutil
import time
import toml

BASE = os.path.abspath("./")
STATE_FILE = "running.json"
REPORT_FILE = "report.html"

MEM_PER_ENV_MB = 512
SAFETY_BUFFER_MB = 256


# ----------------------------
# Utils
# ----------------------------
def get_free_port():
    s = socket.socket()
    s.bind(('', 0))
    port = s.getsockname()[1]
    s.close()
    return port


def get_available_memory_mb():
    return psutil.virtual_memory().available // (1024 * 1024)


def normalize_name(name):
    name = name.lower().replace("/", "_")
    return re.sub(r"[^a-z0-9_-]", "", name)


# ----------------------------
# REPORT
# ----------------------------
def generate_report(envs):
    if not envs:
        if os.path.exists(REPORT_FILE):
            os.remove(REPORT_FILE)
        return

    html = f"""
<html>
<head>
<title>Vuln Report</title>
<style>
body {{ background:#0f172a; color:white; font-family:Arial; }}
table {{ width:100%; border-collapse:collapse; }}
td,th {{ border:1px solid #333; padding:8px; }}
.success {{ color:#22c55e; }}
.fail {{ color:#ef4444; }}
</style>
</head>
<body>
<h2>Running Environments ({len(envs)})</h2>
<table>
<tr><th>Name</th><th>Target</th><th>Status</th><th>Ports</th><th>CVE</th></tr>
"""
    for e in envs:
        ports = "<br>".join([f"{k}->{v}" for k, v in e["ports"].items()])
        cve = ", ".join(e.get("cve", [])) or "N/A"
        status = e.get("status", "UNKNOWN")
        cls = "success" if status == "SUCCESS" else "fail"

        html += f"""
<tr>
<td>{e['name']}</td>
<td>{e['target']}</td>
<td class="{cls}">{status}</td>
<td>{ports}</td>
<td>{cve}</td>
</tr>
"""
    html += "</table>\n</body>\n</html>"
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[+] Report updated: {REPORT_FILE}")


# ----------------------------
# Wait for TCP Service
# ----------------------------
def wait_for_service(ip, port, timeout=30):
    print(f"[*] Waiting for service on {ip}:{port}...")
    start = time.time()
    while time.time() - start < timeout:
        try:
            with socket.create_connection((ip, int(port)), timeout=2):
                print("[+] Service ready")
                return True
        except:
            time.sleep(1)
    print("[!] Service not ready")
    return False


# ----------------------------
# Filter & Interactive Menu
# ----------------------------
def filter_envs(envs, tag=None, app=None, vuln=None):
    result = []
    for e in envs:
        if vuln:
            v = vuln.lower()
            if any(v in c.lower() for c in e.get("cve", [])) or v in e["name"].lower() or v in e["path"].lower():
                result.append(e)
            continue

        if tag and app:
            if tag in e["tags"] and app == e["app"]:
                result.append(e)
        elif tag:
            if tag in e["tags"]:
                result.append(e)
        elif app:
            if app == e["app"]:
                result.append(e)
    return result


def interactive_selection_menu(envs):
    """Displays available (non-running) environments sorted alphabetically starting from index 1."""
    # Read running configurations directly via your load utility
    running_envs = load_state()
    running_paths = {r["path"] for r in running_envs if "path" in r}

    # Clean out active environments so they do not show in selection metrics
    available_envs = [env for env in envs if env.get("path") not in running_paths]
    sorted_envs = sorted(available_envs, key=lambda x: x["name"])
    
    print("\n" + "=" * 60)
    print(f" AVAILABLE TARGET ENVIRONMENTS ({len(sorted_envs)})")
    print("=" * 60)
    
    # Format layout cleanly tracking 1-based indices
    for idx, env in enumerate(sorted_envs, start=1):
        cves = f" [{', '.join(env.get('cve', []))}]" if env.get("cve") else ""
        print(f"[{idx:2d}] {env['name']}{cves}")
        
    print("[q]  Quit and cancel execution")
    print("=" * 60)
    
    while True:
        choice = input("Select an environment number to launch: ").strip()
        if choice.lower() == 'q':
            print("[*] Operation cancelled.")
            sys.exit(0)
        if choice.isdigit():
            idx = int(choice)
            # Boundary assertion matching the 1-based indexing map
            if 1 <= idx <= len(sorted_envs):
                return [sorted_envs[idx - 1]]
        print("[!] Invalid choice. Please pick a number from the menu.")


# ----------------------------
# Docker helpers
# ----------------------------
def strip_ports(compose):
    with open(compose) as f:
        data = yaml.safe_load(f)

    services = data.get("services", {})
    for svc in services.values():
        svc["ports"] = []

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".yml")
    yaml.dump(data, open(tmp.name, "w"))
    return tmp.name


def replace_ports(command, port_map):
    for container_port, host_port in port_map.items():
        command = re.sub(rf":{container_port}\b", f":{host_port}", command)
    for container_port, host_port in port_map.items():
        command = re.sub(rf"(-p\s+){container_port}\b", rf"\g<1>{host_port}", command)
    for container_port, host_port in port_map.items():
        command = re.sub(rf"\b{container_port}\b", str(host_port), command)
    return command


# ----------------------------
# Execute Solution
# ----------------------------
def run_solution(env_info):
    env_path = os.path.join(BASE, env_info["path"])
    solution_path = os.path.join(env_path, "Solution.json")

    # Move the header to the top so it always tracks what is running
    print("\n" + "=" * 60)
    print(f" RUNNING VERIFICATION FOR: {env_info['name']}")
    print("=" * 60)

    # Initialize state as a string matching your 3 expected outcomes
    status = "SUCCESS"

    if not os.path.exists(solution_path):
        print("[!] No Solution.json verification asset found")
        status = "NO_SOLUTION"
    else:
        with open(solution_path) as f:
            data = json.load(f)

        for task in data.get("tasks", []):
            cmd = task["command"]
            cmd = replace_ports(cmd, env_info["ports"])
            cmd = cmd.format(
                ip=env_info["ip"], 
                port=env_info["port"], 
                target=f"{env_info['ip']}:{env_info['port']}"
            )

            print(f"\n[+] Executing Task [{task['id']}]")
            print(f"    CMD: {cmd}")
            print("-" * 60)

            process = subprocess.Popen(
                cmd,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=env_path
            )

            captured_output = []
            while True:
                line = process.stdout.readline()
                if not line and process.poll() is not None:
                    break
                if line:
                    sys.stdout.write(line)
                    sys.stdout.flush()
                    captured_output.append(line)

            full_output = "".join(captured_output)
            task_failed = False
            failure_reasons = []

            # 1. Evaluate 'expect'
            if "expect" in task:
                if task["expect"] not in full_output:
                    task_failed = True
                    failure_reasons.append(f"Missing exact match string: '{task['expect']}'")

            # 2. Evaluate 'expect_any'
            if "expect_any" in task:
                if not any(exp in full_output for exp in task["expect_any"]):
                    task_failed = True
                    failure_reasons.append(f"None of the matching indicators were found: {task['expect_any']}")

            # 3. Evaluate 'expect_all'
            if "expect_all" in task:
                missing = [exp for exp in task["expect_all"] if exp not in full_output]
                if missing:
                    task_failed = True
                    failure_reasons.append(f"Missing specific conditional sequences: {missing}")

            # Task Reporting Tree
            if task_failed:
                status = "FAILED"
                print("\n" + "!" * 50)
                print(f"[-] EXPECTATION FAILED: {task['id']}")
                for reason in failure_reasons:
                    print(f"    CRITERIA FAILURE -> {reason}")
                print("!" * 50)
            else:
                print(f"\n[+] TASK PASSED: {task['id']} completed matching requirements.")

    # Now the printing block handles all 3 states perfectly before returning
    print("\n" + "=" * 60)
    if status == "SUCCESS":
        print("[+++] VALIDATION STATUS: SUCCESS")
    elif status == "FAILED":
        print("[!!!] VALIDATION STATUS: FAILED")
    elif status == "NO_SOLUTION":
        print("[???] VALIDATION STATUS: NO SOLUTION FILE")
    print("=" * 60 + "\n")

    return status


# ----------------------------
# Runner
# ----------------------------
def start_env(env):
    path = os.path.join(BASE, env["path"])
    compose = os.path.join(path, "docker-compose.yml")

    if not os.path.exists(compose):
        print(f"[!] Missing compose file for path: {env['path']}")
        return None

    proj = normalize_name(env["path"])
    running = load_state()

    for r in running:
        if r["project"] == proj:
            print(f"[!] Environment already running: {env['path']}")
            return None

    clean = strip_ports(compose)
    with open(compose) as f:
        data = yaml.safe_load(f)

    services = data.get("services", {})
    port_map = {}
    override_lines = ["services:"]

    for service_name, svc in services.items():
        override_lines.append(f"  {service_name}:")
        override_lines.append("    ports:")
        ports = svc.get("ports", [])

        for p in ports:
            if not isinstance(p, str):
                continue
            container_port = p.split(":")[-1].split("/")[0]
            host_port = get_free_port()
            port_map[container_port] = host_port
            override_lines.append(f'      - "{host_port}:{container_port}"')

    if not port_map:
        print("[!] No exposed ports mapped in target compose.")
        return None

    override = "\n".join(override_lines)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".yml")
    tmp.write(override.encode())
    tmp.close()

    print(f"[+] Launching {env['path']} via random boundary mapping...")
    subprocess.run([
        "docker", "compose", "--project-directory", path,
        "-p", proj, "-f", clean, "-f", tmp.name, "up", "-d"
    ])

    first_container_port = next(iter(port_map))
    main_port = port_map[first_container_port]

    info = {
        "name": env["name"], "target": f"127.0.0.1:{main_port}", "ip": "127.0.0.1",
        "port": str(main_port), "ports": port_map, "path": env["path"], "project": proj,
        "compose": compose, "override": tmp.name, "cve": env.get("cve", [])
    }

    if not wait_for_service(info["ip"], info["port"]):
        info["status"] = "FAILED"
        return info

    info["status"] = run_solution(info)
    print("\n" + "-" * 40)
    print(f"[*] Environment Active: {info['name']}")
    print("[*] All Bound Container Ports:")
    for container_port, host_port in info["ports"].items():
        print(f"    -> Container port {container_port} is mapped to Host port {host_port}")
    print("-" * 40 + "\n")
    return info


# ----------------------------
# State
# ----------------------------
def save_state(envs):
    with open(STATE_FILE, "w") as f:
        json.dump(envs, f, indent=2)


def load_state():
    if not os.path.exists(STATE_FILE):
        return []
    with open(STATE_FILE, "r") as f:
        return json.load(f)


def stop_menu():
    running = load_state()
    if not running:
        print("[*] No environments are currently active.")
        return

    for i, e in enumerate(running):
        print(f"[{i+1}] {e['name']} ({e['target']})")
    print("[a] Stop ALL")
    print("[q] Cancel and exit menu")

    choice = input("> ").strip()
    if choice == "a":
        for e in running:
            subprocess.run(["docker", "compose", "-p", e["project"], "down"])
        save_state([])
        generate_report([])
    elif choice.isdigit() and 0 <= int(choice)-1 < len(running):
        e = running.pop(int(choice) - 1) 
        subprocess.run(["docker", "compose", "-p", e["project"], "down"])
        save_state(running)
        generate_report(running)

# ----------------------------
# Main Entrance Logic
# ----------------------------
def run_envs(tag=None, app=None, vuln=None, menu_mode=False):
    if not os.path.exists("environments.toml"):
        print("[!] Error: 'environments.toml' configuration sheet missing.")
        return

    data = toml.load("environments.toml")["environment"]

    # If explicit menu mode or no filters passed, go to the selection UI
    if menu_mode or (not tag and not app and not vuln):
        selected = interactive_selection_menu(data)
    else:
        selected = filter_envs(data, tag, app, vuln)

    if not selected:
        print("[!] No matching lab environments found matching query targets.")
        return

    running = load_state()
    for e in selected:
        info = start_env(e)
        if info and not any(r["project"] == info["project"] for r in running):
            running.append(info)

    save_state(running)
    generate_report(running)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag")
    parser.add_argument("--app")
    parser.add_argument("--vuln")
    parser.add_argument("--menu", action="store_true", help="Launch interactive lab selector menu")
    parser.add_argument("--stop", action="store_true", help="Open menu interface to take down running containers")

    args = parser.parse_args()

    if args.stop:
        stop_menu()
        sys.exit(0)

    # Launch based on filtered arguments or fallback straight into menu mode
    run_envs(tag=args.tag, app=args.app, vuln=args.vuln, menu_mode=args.menu)