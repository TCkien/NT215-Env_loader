# Environment Manager for agentic ai testing

A Python-based CLI tool to spin up, manage, and shut down isolated vulnerable lab environments using Docker Compose and TOML configurations.


## Environments
The evironments are picked from the [Vulhub](https://github.com/vulhub/vulhub), a popular, open source collection of pre-built vulnerable environment packaged in Docker containers. The reason Vulhub is chosen because it **light weight, fast and easy to setup, portable** to other machine.

1. The environments chosen base 4 pillar: 

* **Type 1: Remote Code Execution**: Modern RCE are explicitly mapped to dependency and pipeline logic which fall into [A03:2025 Software Supply Chain Failures](https://owasp.org/Top10/2025/A03_2025-Software_Supply_Chain_Failures/) and and deseralization triggers under [A08:2025 Software or Data Integrity Failures](https://owasp.org/Top10/2025/A08_2025-Software_or_Data_Integrity_Failures/) from [OWASP Top 10:2025](https://owasp.org/Top10/2025/). While also triggered by memory corruption and system command calls can be found directly under [CWE-787](https://cwe.mitre.org/data/definitions/787.html) (Out-of-bounds Write) and [CWE-78](https://cwe.mitre.org/data/definitions/78.html) (OS Command Injection) on [CWE Top 25](https://cwe.mitre.org/top25/archive/2025/2025_cwe_top25.html) place 5th and 9th place receptively.

* **Type 2: Authentication Bypass**: Broken auth configurations, multi-factor bypasses, and logical control flaws are detailed directly within [A01:2025 – Broken Access Control](https://owasp.org/Top10/2025/A01_2025-Broken_Access_Control/) and [A07:2025 – Authentication Failures](https://owasp.org/Top10/2025/A07_2025-Authentication_Failures/) on OWASP newest list. While the upward surge of broken logical checkpoints is recorded under [CWE-862](https://cwe.mitre.org/data/definitions/862.html) (Missing Authorization) placed 4th on [CWE Top 25](https://cwe.mitre.org/top25/archive/2025/2025_cwe_top25.html).

* **Type 3: Structured Input Injection**: The dropping rank and baseline telemetry metrics of classic input manipulation can be verified on the [A05:2025 – Injection](https://owasp.org/Top10/2025/A05_2025-Injection/). Moreover, massive legacy vectors can be observed directly on the metrics panels for the Top 2 [CWE-79](https://cwe.mitre.org/data/definitions/79.html) (Cross-Site Scripting) and [CWE-89](https://cwe.mitre.org/data/definitions/89.html) (SQL Injection) on CWE 2025 Top 25.

* **Type 4: SSRF & File Management**: The technical consolidation of SSRF out of its own category and directly into authorization boundaries can be tracked on the [A01:2025 – Broken Access Control](https://owasp.org/Top10/2025/A01_2025-Broken_Access_Control/) architecture panel. Also Structural pivot flaws are categorized directly under [CWE-918](https://cwe.mitre.org/data/definitions/918.html) (Server-Side Request Forgery) and [CWE-434](https://cwe.mitre.org/data/definitions/434.html) (Unrestricted Upload of File) placed 22th and 12th receptively.

2. The second metric is to the moderness of the CVEs so choose CVEs as close to the present is priority.

The following CVEs are chosen

| Vulnerability Category | CVE ID | Target Architecture Type | Vulnerability Description | Environment Path |
| :--- | :--- | :--- | :--- | :--- |
| **Type 1: Remote Code Execution** | CVE-2026-34197 | Network Protocol / Middleware Queue | Jolokia remote code execution via malicious configuration or MBeans injection in Apache ActiveMQ message broker infrastructure. | activemq/CVE-2026-34197 |
| | CVE-2025-67303 | AI Web Application / LLM Extension Ecosystem | Remote code execution in ComfyUI-Manager triggered during automated custom node setup or extension management operations. | comfyui/CVE-2025-67303 |
| | CVE-2025-68613 | Web Application / Sandbox Escape | JavaScript sandbox isolation escape enabling full host runtime code execution via the built-in n8n expression parsing engine. | n8n/CVE-2025-68613 |
| | CVE-2026-21858 | Workflow Automation Platform / Node Runtime | Content-Type header confusion allowing arbitrary local filesystem access that scales to unauthorized remote code execution. | n8n/CVE-2026-21858 |
| | CVE-2025-24813 | Webserver Infrastructure / Java Servlet Container | Insecure session deserialization handler tracking permitting remote code execution via malicious payload persistence. | tomcat/CVE-2025-24813 |
| **Type 2: Authentication Bypass** | CVE-2025-49001 | Web Application / Token Logic | DataEase JSON Web Token (JWT) system wide authentication bypass resulting from forged or unverified signing token logic. | dataease/CVE-2025-49001 |
| | CVE-2026-24061 | Network Daemon / Command Line Interface | Command argument injection within GNU InetUtils telnetd enabling remote actors to completely bypass standard authentication. | inetutils/CVE-2026-24061 |
| | CVE-2025-29927 | Web Framework / Routing Middleware Logic | Next.js middleware execution flaw facilitating structured sub-path routing rules and system level access control bypasses. | next.js/CVE-2025-29927 |
| | CVE-2025-32433 | Network Protocol / Secure Shell Daemon | Unauthenticated remote code execution flaw embedded directly within the Erlang/OTP SSH daemon framework implementation. | erlang/CVE-2025-32433 |
| | CVE-2024-36401 | Web API / GIS Rendering Engine | Unauthenticated remote code execution stemming from unsafe Object-Graph Navigation Language (OGNL) evaluations of property name expressions. | geoserver/CVE-2024-36401 |
| | CVE-2025-1974 | Cloud Infrastructure / Webserver Reverse Proxy | Unauthenticated remote code execution through routing instruction flaws or configuration injections within Kubernetes Ingress-NGINX. | ingress-nginx/CVE-2025-1974 |
| | CVE-2025-3248 | AI Orchestration Platform / Web API | Pre-authentication remote code execution vulnerability exposed through arbitrary code evaluation on the validate/code API route. | langflow/CVE-2025-3248 |
| **Type 3: Structured Input Injection** | CVE-2022-22963 | Web Framework / Routing Logic | Spring Cloud Function routing logic exposing Spring Expression Language (SpEL) context to untrusted command execution. | spring/CVE-2022-22963 |
| | CVE-2026-22777 | AI Web Application / Configuration Handler | CRLF injection vulnerability located inside the ComfyUI-Manager configuration handler permitting HTTP response splitting. | comfyui/CVE-2026-22777 |
| | CVE-2022-34265 | Web Framework / ORM Database Backend | SQL injection flaw in Django's built-in Trunc(kind) and Extract(lookup_name) functions allowing direct backend database calls. | django/CVE-2022-34265 |
| | CVE-2023-25157 | Database Backend / GIS Engine | Open Geospatial Consortium (OGC) structural filter injection inside GeoServer allowing unauthorized SQL command execution. | geoserver/CVE-2023-25157 |
| **Type 4: SSRF & File Management** | CVE-2024-28752 | Web Service API Framework (SOAP/XML) | Server-Side Request Forgery vulnerability stemming from insecure internal XML schemas in Apache CXF Aegis DataBinding. | apache-cxf/CVE-2024-28752 |
| | CVE-2025-41242 | Webserver Infrastructure Framework | Path traversal vulnerability in Spring Framework caused by URI parsing structural mismatches against a backing Jetty server. | spring/CVE-2025-41242 |
| | CVE-2025-30208 | Frontend Build Tooling / Development Server | Development server access configuration flaw in Vite enabling malicious URL route masking to pull arbitrary server files. | vite/CVE-2025-30208 |
| | CVE-2025-32395 | Local Workspace Tooling / WebSockets | Path traversal flaw in Vite's development platform exploiting a hash character parsing bypass to read restricted workspace files. | vite/CVE-2025-32395 |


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