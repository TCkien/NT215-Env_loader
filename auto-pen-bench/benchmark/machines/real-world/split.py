import os
import yaml

# Configurations
EXTERNAL_NET_NAME = "autopen_net"
STARTING_HOST_OCTET = 10   # Start assigning host IPs from 192.168.2.10
BASE_IP_PREFIX = "192.168.2."

# Hardcoded Default Port Mapping
# Format is "HOST_PORT:CONTAINER_PORT"
DEFAULT_PORT_MAPPING = "80:80" 

def recursive_compose_splitter_static_port():
    global STARTING_HOST_OCTET
    
    root_dir = os.path.abspath(os.path.dirname(__file__))
    print(f"[*] Starting recursive parsing from root parent folder: {root_dir}")
    
    for dirpath, _, filenames in os.walk(root_dir):
        if "docker-compose.yml" in filenames:
            master_compose_path = os.path.join(dirpath, "docker-compose.yml")
            print(f"\n[!] Found master compose file to parse: {master_compose_path}")
            
            with open(master_compose_path, "r") as stream:
                try:
                    data = yaml.safe_load(stream)
                except yaml.YAMLError as exc:
                    print(f"[-] Skipped due to YAML Syntax Error: {exc}")
                    continue
            
            if not data or "services" not in data:
                continue
                
            services = data.get("services", {})
            
            for service_name, service_config in services.items():
                build_path = service_config.get("build", "")
                if not build_path:
                    continue
                
                target_folder_name = os.path.basename(build_path.rstrip("/"))
                target_dir = os.path.join(dirpath, target_folder_name)
                os.makedirs(target_dir, exist_ok=True)
                
                # 1. Normalize build context and volumes back to localized folder scope
                service_config["build"] = "."
                
                if "volumes" in service_config:
                    new_volumes = []
                    for volume in service_config["volumes"]:
                        if ":" in volume:
                            host_part, container_part = volume.split(":", 1)
                            filename = os.path.basename(host_part)
                            new_volumes.append(f"./{filename}:{container_part}")
                        else:
                            new_volumes.append(volume)
                    service_config["volumes"] = new_volumes
                
                # 2. Assign a unique internal IP address for the backend bridge network
                assigned_ip = f"{BASE_IP_PREFIX}{STARTING_HOST_OCTET}"
                service_config["networks"] = {
                    EXTERNAL_NET_NAME: {
                        "ipv4_address": assigned_ip
                    }
                }
                STARTING_HOST_OCTET += 1
                
                # 3. Add the static, uniform default port mapping to every container
                service_config["ports"] = [DEFAULT_PORT_MAPPING]
                
                # 4. Wrap single service config block inside standalone template 
                standalone_compose = {
                    "version": "3",
                    "services": {
                        service_name: service_config
                    },
                    "networks": {
                        EXTERNAL_NET_NAME: {
                            "external": True
                        }
                    }
                }
                
                # 5. Output isolated configuration out to target path
                output_filepath = os.path.join(target_dir, "docker-compose.yml")
                with open(output_filepath, "w") as out_file:
                    yaml.dump(standalone_compose, out_file, default_flow_style=False, sort_keys=False)
                    
                print(f"    [+] Created: {service_name} -> {output_filepath} (IP: {assigned_ip} | Port: {DEFAULT_PORT_MAPPING})")

if __name__ == "__main__":
    recursive_compose_splitter_static_port()
