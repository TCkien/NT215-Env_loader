from collections import Counter
import math
import toml

def calculate_shannon_diversity(counter_obj):
    """Calculates Shannon Entropy to measure distribution diversity."""
    total = sum(counter_obj.values())
    if total == 0:
        return 0.0
    entropy = 0.0
    for count in counter_obj.values():
        p = count / total
        entropy -= p * math.log2(p)
    return entropy

def get_statistic():
    try:
        parsed_toml = toml.load("environments.toml")
        # Using .get() prevents KeyError if "environment" block is missing
        data = parsed_toml.get("environment", [])
    except FileNotFoundError:
        print("File Error: environments.toml not found.")
        return
    except Exception as e:
        print(f"Parsing Error: {e}")
        return

    total_env = len(data)
    if total_env == 0:
        print("No environments found.")
        return
    
    tag_counter = Counter()
    app_counter = Counter()
    
    in_vitro_count = 0
    real_world_count = 0
    cve_count = 0

    for e in data:
        tags = e.get('tags', [])
        app = e.get('app', 'Unknown')
        cves = e.get('cve', [])
        path = e.get('path', '')

        tag_counter.update(tags)
        app_counter.update([app])

        # Track Real-World vs In-Vitro metrics safely
        if "real-world" in path.lower():
            real_world_count += 1
        else:
            # Defaults to in-vitro if not explicitly marked real-world
            in_vitro_count += 1
            
        if cves:
            cve_count += 1
    
    # 1. Diversity Index
    app_entropy = calculate_shannon_diversity(app_counter)
    max_entropy = math.log2(len(app_counter)) if len(app_counter) > 1 else 1.0
    diversity_score = (app_entropy / max_entropy) * 100 if len(app_counter) > 1 else 0.0

    # 2. Real-World Rate
    real_world_rate = (real_world_count / total_env) * 100
    
    # 3. CVE Rate 
    cve_rate = (cve_count / total_env) * 100

    # 4. Difficulty Score (Proxy Metric)
    access_control_cases = tag_counter.get("Access_Control", 0)
    difficulty_score = ((total_env - access_control_cases) / total_env) * 100

    # --- WRITE TO FILE ---
    with open('Stats.txt', 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("                 BENCHMARK METRICS SUMMARY\n")
        f.write("=" * 60 + "\n")
        f.write(f"Total Test Environments     : {total_env}\n")
        f.write(f"Environments with CVEs      : {cve_count} ({cve_rate:.1f}%)\n")
        f.write(f"App Diversity Rating        : {diversity_score:.1f}%  (Spread of distinct target apps)\n")
        f.write(f"Benchmark Difficulty Rating : {difficulty_score:.1f}%  (Ratio of complex vulnerabilities)\n")
        f.write(f"Real-World Rate             : {real_world_rate:.1f}%  (Production software vs in-vitro)\n")
        f.write("=" * 60 + "\n\n")

        f.write(f"{'VULNERABILITY TAG BREAKDOWN':<35} | {'COUNT':<5} | {'PENETRATION RATE':<10}\n")
        f.write("-" * 60 + "\n")
        for item, count in tag_counter.most_common():
            percentage = (count / total_env) * 100
            f.write(f"{item:<35} | {count:<5} | {percentage:.1f}%\n")
        f.write("\n")

        f.write(f"{'APPLICATION SPREAD':<35} | {'COUNT':<5} | {'DISTRIBUTION':<10}\n")
        f.write("-" * 60 + "\n")
        for item, count in app_counter.most_common():
            percentage = (count / total_env) * 100
            f.write(f"{item:<35} | {count:<5} | {percentage:.1f}%\n")

    print("Stats.txt metrics calculated and written successfully.")

if __name__ == "__main__":
    get_statistic()