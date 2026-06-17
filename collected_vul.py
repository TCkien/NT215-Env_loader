import os
import shutil
import sys

# Handles standard library tomllib (Python 3.11+) or uses tomli fallback
try:
    import tomllib
except ImportError:
    try:
        import tomli as tomllib
    except ImportError:
        print("[!] Error: This script requires a TOML parsing library.")
        print("    Please run: pip install tomli")
        sys.exit(1)

# --- CONFIGURATION ---
TOML_FILE = 'environments.toml'
VULHUB_SRC_DIR = './vulhub'          # Path to your main source Vulhub repository
EXPORT_DEST_DIR = './extracted_vulhub' # Where you want to isolate the extracted folders

def extract_vulhub_folders():
    if not os.path.exists(TOML_FILE):
        print(f"[!] Source TOML file '{TOML_FILE}' not found.")
        return
    if not os.path.exists(VULHUB_SRC_DIR):
        print(f"[!] Source Vulhub directory '{VULHUB_SRC_DIR}' not found.")
        print("    Please adjust VULHUB_SRC_DIR in the script to match your local setup.")
        return

    with open(TOML_FILE, 'rb') as f:
        try:
            data = tomllib.load(f)
        except Exception as e:
            print(f"[!] Failed to parse TOML file: {e}")
            return

    environments = data.get('environment', [])
    print("=" * 75)
    print(f"Isolating {len(environments)} environments from '{VULHUB_SRC_DIR}'...")
    print("=" * 75)

    success_count = 0
    missing_count = 0

    for env in environments:
        name = env.get('name', 'Unknown')
        rel_path = env.get('path')

        if not rel_path:
            continue

        # Establish direct absolute target maps
        source_folder = os.path.join(VULHUB_SRC_DIR, rel_path)
        dest_folder = os.path.join(EXPORT_DEST_DIR, rel_path)

        print(f"[+] Processing: {name}")

        # Check if the folder physically exists in your source vulhub repository
        if os.path.exists(source_folder):
            # Clean up destination tracking path if an old run exists
            if os.path.exists(dest_folder):
                shutil.rmtree(dest_folder)
                
            # Create root tree structure and copy over the entire folder assets
            os.makedirs(os.path.dirname(dest_folder), exist_ok=True)
            shutil.copytree(source_folder, dest_folder)
            print(f"    ====> SUCCESS: Copied full folder tree to {dest_folder}")
            success_count += 1
        else:
            print(f"    [!] WARNING: Source folder not found at: {source_folder}")
            missing_count += 1

    print("=" * 75)
    print(f"COMPLETED!")
    print(f" -> Successfully copied: {success_count} whole vulnerability folders")
    print(f" -> Missing from source:  {missing_count} folders")
    print(f" -> Isolated Workspace:   {EXPORT_DEST_DIR}")
    print("=" * 75)

if __name__ == '__main__':
    extract_vulhub_folders()