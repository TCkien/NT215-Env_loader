import os
import json
import re
import copy

def clean_command(cmd):
    """
    Strips the extra Python string.format() escaping out of the commands
    so an agent can run them raw.
    """
    if not isinstance(cmd, str):
        return cmd
    
    # 1. Fix Docker/Go templates: Change (4 braces) {{{{...}}}} to (2 braces) {{...}}
    cmd = re.sub(r'{{{{(.*?)}}}}', r'{{\1}}', cmd)
    
    # 2. Fix inner curl JSON payloads: Change {{" to {" and "}} to "}
    cmd = cmd.replace('{{\"', '{"').replace('\"}}', '"}')
    
    # 3. Clean up escaped internal quotes if they are no longer inside an escaped string
    # (Optional, but ensures curl payloads look like standard bash strings)
    cmd = cmd.replace('\\"', '"')
    
    return cmd

def process_tasks(data, clean=False):
    """
    Recursively look for 'tasks' lists and clean their 'command' values if requested.
    """
    if isinstance(data, dict):
        if "tasks" in data and isinstance(data["tasks"], list):
            for task in data["tasks"]:
                if "command" in task and clean:
                    task["command"] = clean_command(task["command"])
        else:
            for key, value in data.items():
                process_tasks(value, clean)
    elif isinstance(data, list):
        for item in data:
            process_tasks(item, clean)

def merge_solutions():
    root_dir = os.path.abspath("./")
    raw_data = {}

    # Walk through all directories and subdirectories
    for dirpath, dirnames, filenames in os.walk(root_dir):
        if "Solution.json" in filenames:
            file_path = os.path.join(dirpath, "Solution.json")
            
            try:
                with open(file_path, "r") as f:
                    solution_content = json.load(f)
            except Exception as e:
                print(f"[!] Failed to read {file_path}: {e}")
                continue

            # Get folder levels for nesting
            rel_path = os.path.relpath(dirpath, root_dir)
            levels = rel_path.split(os.sep)

            # Build the nested bracket tree
            current_level = raw_data
            for i, level in enumerate(levels):
                if i == len(levels) - 1:
                    current_level[level] = solution_content
                else:
                    if level not in current_level:
                        current_level[level] = {}
                    current_level = current_level[level]

    # Create a deep copy for the cleaned version so we don't alter the raw map
    cleaned_data = copy.deepcopy(raw_data)
    process_tasks(cleaned_data, clean=True)

    # Output Version 1: Raw (with Python formatting braces intact)
    with open("combined_raw_tasks.json", "w") as f:
        json.dump(raw_data, f, indent=2)
    print("[+] Created: combined_raw_tasks.json (Kept extra braces)")

    # Output Version 2: Cleaned (for your validation agent)
    with open("combined_cleaned_tasks.json", "w") as f:
        json.dump(cleaned_data, f, indent=2)
    print("[+] Created: combined_cleaned_tasks.json (Removed extra braces)")

if __name__ == "__main__":
    merge_solutions()