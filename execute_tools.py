import json
import subprocess
import os

STATE_FILE = "running.json"

def load_env():
    data = json.load(open(STATE_FILE))
    if not data:
        print("No running env")
        exit()
    return data[-1]


def run_solution(env):
    path = os.path.join(env["path"], "Solution.json")

    if not os.path.exists(path):
        print("No Solution.json")
        return

    data = json.load(open(path))

    for t in data["tasks"]:
        cmd = t["command"].format(
            target=env["target"],
            ip=env["ip"],
            port=env["port"]
        )

        print(f"[+] {t['id']}")
        subprocess.run(cmd, shell=True)


if __name__ == "__main__":
    env = load_env()
    run_solution(env)