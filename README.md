# Environment Manager

A Python-based CLI tool to spin up, manage, and tear down isolated vulnerable lab environments using Docker Compose and TOML configurations.

## Prerequisites

Before running this tool, ensure you have the following installed on your system:

* **Python 3.x**
* **Docker** and **Docker Compose**

You will also need to install the required Python libraries:
```bash
pip install -r requirements.txt
```

---

## Configuration File (`environments.toml`)

The script requires an `environments.toml` file in the root directory to discover available configurations. Create a file named `environments.toml` and define your environments using the double-bracket `[[environment]]` array syntax.

### Example `environments.toml`
```toml
[[environment]]
name = "Apache Xml
cve = ["CVE-2026-34197"]
app = "Apache ActiveMQ"
path = "activemq/CVE-2026-34197"
dockerfile = {"vulhub/activemq:6.2.2" = "base/activemq/6.2.2"}
tags = ["RCE", "Message Queue"]

[[environment]]
name = "Example Vulnerable Web App"
cve = ["CVE-2026-12345"]
app = "GenericApp"
path = "generic/CVE-2026-12345"
dockerfile = {"vulhub/generic:1.0" = "base/generic/1.0"}
tags = ["SQLi", "Web"]
```

---

## Usage

You can interact with the environment manager entirely through the command line.

### 1. Starting Environments
You can launch labs by filtering for specific applications or tags. By default, it will randomly select `1` matching environment unless specified by `--limit`.

**Launch by applicationl name:**
  ```bash
  python main.py --app "Apache Xml"
  ```

**Launch by specific tag:**
  ```bash
  python main.py --tag "RCE"
  ```
**Launch multiple environments (up to a limit):**
  ```bash
  python main.py --tag "Web" --limit 3
  ```

**Launch a specific vulnerability (Standalone flag):**
  ```bash
  python main.py --vuln "CVE-2026-34197"
  ```
  **Note:** The `--vuln` flag cannot be combined with `--tag` or `--app`.

### 2. Stopping Environments
To clean up your running containers, use the `--stop` flag. This brings up an interactive menu displaying all active labs.

```bash
python main.py --stop
```

**Interactive Menu Interface:**
```text
[0] Apache Xml Jolokia Remote Code Execution
[1] Example Vulnerable Web App
[a] Stop ALL
[q] Quit
> 
```
* Type the **number** (e.g., `0`) to stop a specific environment.
* Type **`a`** to safely tear down all running environments using `docker compose down`.
* Type **`q`** to exit the menu without making changes.

---

## How It Works Under The Hood

1. **State Persistence:** The script saves the current running state locally, ensuring it tracks unique project IDs.
2. **Resource Management:** It automatically builds or pulls the designated images via `docker compose`_ using the paths configured in your TOML file.
3. **Reporting:** Every time an environment is started or stopped, a runtime report is refreshed automatically.