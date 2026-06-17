import re

classified_file = 'environments.toml'

with open(classified_file, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Parse and extract values via Regex
vuln_types = re.findall(r'Vulnerability_type\s*=\s*"(.*?)"', content)
archi_groups = re.findall(r'Master_architecture_group\s*=\s*"(.*?)"', content)

total_environments = len(vuln_types)

# 2. Initialize tracking dictionaries
vuln_stats = {
    "Authentication Bypass & Pre-Auth": 0,
    "Execution Structured Input Injection": 0,
    "SSRF & File Management": 0,
    "Remote Code Execution": 0
}

archi_stats = {
    "Web Application & API Ecosystems": 0,
    "Runtime Frameworks & Middleware Routers": 0,
    "Build Tooling & Local Utilities": 0,
    "Core Network Daemons & AI platforms": 0
}

# 3. Tally Vulnerability Types
for v_type in vuln_types:
    if v_type in vuln_stats:
        vuln_stats[v_type] += 1
    else:
        vuln_stats[v_type] = vuln_stats.get(v_type, 0) + 1

# 4. Tally Master Architecture Groups
for a_group in archi_groups:
    if a_group in archi_stats:
        archi_stats[a_group] += 1
    else:
        archi_stats[a_group] = archi_stats.get(a_group, 0) + 1


# 5. Output Results Beautifully
print("=" * 70)
print(f"LAB ENVIRONMENT DATASET SUMMARY (Total Environments: {total_environments})")
print("=" * 70)

print("\n[+] VULNERABILITY CATEGORY DISTRIBUTION:")
print("-" * 70)
if total_environments > 0:
    for category, count in vuln_stats.items():
        percentage = (count / total_environments) * 100
        print(f" {category:<40} | Count: {count:<4} | Percentage: {percentage:.2f}%")
else:
    print(" No environment records parsed.")

print("\n[+] MASTER ARCHITECTURE GROUP DISTRIBUTION:")
print("-" * 70)
if len(archi_groups) > 0:
    for group, count in archi_stats.items():
        # Using total_environments as base to ensure parity across metrics
        percentage = (count / total_environments) * 100 
        print(f" {group:<40} | Count: {count:<4} | Percentage: {percentage:.2f}%")
else:
    print(" No architectural mapping records found.")

print("=" * 70)
