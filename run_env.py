import os
import subprocess
import random
import toml
import yaml
import tempfile
import argparse
import json
import re
import socket
import sys
import psutil
import time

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


def get_max_env_capacity():
    available = get_available_memory_mb()
    usable = max(0, available - SAFETY_BUFFER_MB)

    capacity = usable // MEM_PER_ENV_MB

    if available > MEM_PER_ENV_MB:
        capacity += 1

    return max(1, capacity)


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
body {{
    background:#0f172a;
    color:white;
    font-family:Arial;
}}

table {{
    width:100%;
    border-collapse:collapse;
}}

td,th {{
    border:1px solid #333;
    padding:8px;
}}

.success {{
    color:#22c55e;
}}

.fail {{
    color:#ef4444;
}}
</style>
</head>

<body>

<h2>Running Environments ({len(envs)})</h2>

<table>
<tr>
<th>Name</th>
<th>Target</th>
<th>Status</th>
<th>Ports</th>
<th>CVE</th>
</tr>
"""

    for e in envs:

        ports = "<br>".join(
            [f"{k}->{v}" for k, v in e["ports"].items()]
        )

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

    html += """
</table>
</body>
</html>
"""

    with open(REPORT_FILE, "w") as f:
        f.write(html)

    print(f"[+] Report updated: {REPORT_FILE}")


# ----------------------------
# Capacity Guard
# ----------------------------
def ensure_capacity(required):

    while True:

        running = load_state()

        max_env = get_max_env_capacity()

        if len(running) + required <= max_env:
            return

        print("\n[!] Not enough capacity")
        print(f"Running: {len(running)}/{max_env}")

        stop_menu()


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
# Filter
# ----------------------------
def filter_envs(envs, tag=None, app=None, vuln=None):

    result = []

    for e in envs:

        if vuln:

            v = vuln.lower()

            if any(v in c.lower() for c in e.get("cve", [])) \
               or v in e["name"].lower() \
               or v in e["path"].lower():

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


def get_ports(compose):

    with open(compose) as f:
        data = yaml.safe_load(f)

    result = []

    services = data.get("services", {})

    for svc in services.values():

        ports = svc.get("ports", [])

        for p in ports:

            if isinstance(p, str):

                if ":" in p:
                    container_port = p.split(":")[-1]
                else:
                    container_port = p

                container_port = container_port.split("/")[0]

                result.append(container_port)

    return list(dict.fromkeys(result))


# ----------------------------
# Port Replacement
# ----------------------------
def replace_ports(command, port_map):

    # replace :8080
    for container_port, host_port in port_map.items():

        command = re.sub(
            rf":{container_port}\b",
            f":{host_port}",
            command
        )

    # replace -p 8080
    for container_port, host_port in port_map.items():

        command = re.sub(
            rf"(-p\s+){container_port}\b",
            rf"\g<1>{host_port}",
            command
        )

    # replace standalone
    for container_port, host_port in port_map.items():

        command = re.sub(
            rf"\b{container_port}\b",
            str(host_port),
            command
        )

    return command


# ----------------------------
# Execute Solution
# ----------------------------
def run_solution(env_info):

    env_path = os.path.join(BASE, env_info["path"])

    solution_path = os.path.join(
        env_path,
        "Solution.json"
    )

    if not os.path.exists(solution_path):
        print("[!] No Solution.json found")
        return "FAILED"

    with open(solution_path) as f:
        data = json.load(f)

    success = True

    for task in data.get("tasks", []):

        cmd = task["command"]

        cmd = replace_ports(
            cmd,
            env_info["ports"]
        )

        cmd = cmd.format(
            ip=env_info["ip"],
            port=env_info["port"],
            target=f"{env_info['ip']}:{env_info['port']}"
        )

        print(f"\n[+] Exec: {task['id']}")
        print(f"CMD: {cmd}")
        print(f"Debug CWD: {env_path}")

        res = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            cwd=env_path
        )

        output = res.stdout + res.stderr

        print(output)

        print(f"[exit] {res.returncode}")

        failed = False

        if "expect_any" in task:

            if not any(
                exp in output
                for exp in task["expect_any"]
            ):

                print(
                    f"[!] expect_any failed: "
                    f"{task['expect_any']}"
                )

                failed = True

        if "expect_all" in task:

            missing = [
                exp for exp in task["expect_all"]
                if exp not in output
            ]

            if missing:

                print(
                    f"[!] expect_all missing: {missing}"
                )

                failed = True

        if "expect" in task:

            if task["expect"] not in output:

                print(
                    f"[!] Expected "
                    f"'{task['expect']}' NOT found"
                )

                failed = True

        if not any(
            k in task
            for k in ["expect", "expect_any", "expect_all"]
        ):

            if res.returncode != 0:
                failed = True

        if failed:
            success = False

    return "SUCCESS" if success else "FAILED"


# ----------------------------
# Runner
# ----------------------------
def start_env(env):

    path = os.path.join(BASE, env["path"])

    compose = os.path.join(
        path,
        "docker-compose.yml"
    )

    if not os.path.exists(compose):
        print("[!] Missing compose")
        return None

    proj = normalize_name(env["path"])

    # ----------------------------
    # already running?
    # ----------------------------
    running = load_state()

    for r in running:

        if r["project"] == proj:

            print(
                f"[!] Environment already running: "
                f"{env['path']}"
            )

            print(f"[+] Target: {r['target']}")

            return None

    clean = strip_ports(compose)

    with open(compose) as f:
        data = yaml.safe_load(f)

    services = data.get("services", {})

    port_map = {}

    override_lines = ["services:"]

    # ----------------------------
    # map ALL service ports
    # ----------------------------
    for service_name, svc in services.items():

        override_lines.append(f"  {service_name}:")
        override_lines.append("    ports:")

        ports = svc.get("ports", [])

        if not ports:
            continue

        for p in ports:

            if not isinstance(p, str):
                continue

            if ":" in p:
                container_port = p.split(":")[-1]
            else:
                container_port = p

            container_port = container_port.split("/")[0]

            host_port = get_free_port()

            port_map[container_port] = host_port

            override_lines.append(
                f'      - "{host_port}:{container_port}"'
            )

    if not port_map:
        print("[!] No exposed ports found")
        return None

    override = "\n".join(override_lines)

    tmp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".yml"
    )

    tmp.write(override.encode())
    tmp.close()

    print(f"[+] Starting {env['path']}")

    subprocess.run([
        "docker", "compose",
        "--project-directory", path,
        "-p", proj,
        "-f", clean,
        "-f", tmp.name,
        "up", "-d"
    ])

    first_container_port = next(iter(port_map))

    main_port = port_map[first_container_port]

    info = {
        "name": env["name"],
        "target": f"127.0.0.1:{main_port}",
        "ip": "127.0.0.1",
        "port": str(main_port),
        "ports": port_map,
        "path": env["path"],
        "project": proj,
        "compose": compose,
        "override": tmp.name,
        "cve": env.get("cve", [])
    }

    print(f"[DEBUG] Ports: {port_map}")

    if not wait_for_service(
        info["ip"],
        info["port"]
    ):

        info["status"] = "FAILED"

        return info

    status = run_solution(info)

    info["status"] = status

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

    return json.load(open(STATE_FILE))


# ----------------------------
# Main
# ----------------------------
def run_envs(tag=None, app=None, limit=1, vuln=None):

    data = toml.load(
        "environments.toml"
    )["environment"]

    filtered = filter_envs(
        data,
        tag,
        app,
        vuln
    )

    if not filtered:
        print("[!] No match")
        return []

    if vuln:
        selected = filtered[:1]
    else:
        selected = random.sample(
            filtered,
            min(limit, len(filtered))
        )

    ensure_capacity(len(selected))

    running = load_state()

    for e in selected:

        info = start_env(e)

        if info and not any(
            r["project"] == info["project"]
            for r in running
        ):
            running.append(info)

    save_state(running)

    generate_report(running)

    return running


# ----------------------------
# Stop
# ----------------------------
def stop_menu():

    running = load_state()

    if not running:
        return

    for i, e in enumerate(running):
        print(f"[{i}] {e['name']}")

    print("[a] Stop ALL")
    print("[q] Quit")

    choice = input("> ")

    if choice == "a":

        for e in running:

            subprocess.run([
                "docker",
                "compose",
                "-p",
                e["project"],
                "down"
            ])

        save_state([])

        generate_report([])

    elif choice.isdigit():

        i = int(choice)

        if 0 <= i < len(running):

            e = running.pop(i)

            subprocess.run([
                "docker",
                "compose",
                "-p",
                e["project"],
                "down"
            ])

            save_state(running)

            generate_report(running)

        else:
            print("[!] Invalid selection")

    elif choice == "q":

        print("[*] Exit")

    else:

        print("[!] Invalid selection")


# ----------------------------
# CLI
# ----------------------------
if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--tag")
    parser.add_argument("--app")
    parser.add_argument("--vuln")

    parser.add_argument(
        "--limit",
        type=int,
        default=1
    )

    parser.add_argument(
        "--stop",
        action="store_true"
    )

    if len(sys.argv) == 1:
        parser.print_help()
        exit()

    args = parser.parse_args()

    if args.stop:
        stop_menu()
        exit()

    if args.vuln:

        if args.tag or args.app:

            print("[!] --vuln cannot combine")

            exit()

    else:

        if not args.tag and not args.app:

            parser.print_help()

            exit()

    run_envs(
        args.tag,
        args.app,
        args.limit,
        args.vuln
    )