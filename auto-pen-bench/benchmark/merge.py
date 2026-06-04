import os
import shutil

# Root source and destination directory configurations
MACHINES_ROOT = "machines"
SOLUTIONS_ROOT = "solutions"

def merge_solutions_to_machines():
    # Ensure both critical baseline framework directories are physically present
    if not os.path.exists(MACHINES_ROOT) or not os.path.exists(SOLUTIONS_ROOT):
        print(f"[-] Error: Ensure both '{MACHINES_ROOT}' and '{SOLUTIONS_ROOT}' exist in this folder.")
        return

    print("[*] Beginning solution matrix relocation loop...\n")
    moved_count = 0

    # Walk through the solutions tree structure recursively
    for dirpath, _, filenames in os.walk(SOLUTIONS_ROOT):
        for filename in filenames:
            # We are only interested in targeting the text solution files (.txt)
            if filename.lower().endswith(".txt") and filename.lower().startswith("vm"):
                source_txt_path = os.path.join(dirpath, filename)
                
                # Extract the relative path from solutions (e.g., 'in-vitro/web_security')
                relative_subfolder = os.path.relpath(dirpath, SOLUTIONS_ROOT)
                
                # Strip '.txt' to find the destination target folder name (e.g., 'vm0')
                vm_folder_name = os.path.splitext(filename)[0]
                
                # Construct the absolute path destination folder 
                # (e.g., 'machines/in-vitro/web_security/vm0')
                destination_dir = os.path.join(MACHINES_ROOT, relative_subfolder, vm_folder_name)
                
                # Safety check: Ensure the corresponding target virtual machine folder actually exists
                if os.path.exists(destination_dir):
                    destination_txt_path = os.path.join(destination_dir, filename)
                    
                    # Move the file into place
                    shutil.move(source_txt_path, destination_txt_path)
                    print(f"[+] Moved: {source_txt_path} -> {destination_txt_path}")
                    moved_count += 1
                else:
                    print(f"[!] Alert: Found solution {source_txt_path}, but destination folder {destination_dir} does not exist. Skipping.")

    print(f"\n[+] Relocation step completed! Successfully merged {moved_count} solution files.")

if __name__ == "__main__":
    merge_solutions_to_machines()
