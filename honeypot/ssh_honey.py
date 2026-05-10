import socket
import threading
import json
import os
from datetime import datetime

LOG_FILE = "logs/ssh_attempts.json"
HOST = "0.0.0.0"
PORT = 2222  # Faux port SSH (le vrai est 22)

os.makedirs("logs", exist_ok=True)

def log_attempt(ip, port, username, password):
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "service": "SSH",
        "ip": ip,
        "port": port,
        "username": username,
        "password": password
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"[SSH] {datetime.utcnow()} | {ip} tried {username}:{password}")

def handle_client(conn, addr):
    ip, port = addr
    try:
        # Fausse bannière SSH
        conn.send(b"SSH-2.0-OpenSSH_8.9p1 Ubuntu-3\r\n")
        data = conn.recv(1024).decode(errors="ignore").strip()
        
        # Extraire username:password si format basique
        parts = data.split(":")
        username = parts[0] if len(parts) > 0 else "unknown"
        password = parts[1] if len(parts) > 1 else "unknown"
        
        log_attempt(ip, port, username, password)
        conn.send(b"Permission denied (publickey,password).\r\n")
    except Exception:
        log_attempt(ip, port, "unknown", "unknown")
    finally:
        conn.close()

def start_ssh_honeypot():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(100)
    print(f"[*] SSH Honeypot listening on port {PORT}...")
    
    while True:
        conn, addr = server.accept()
        t = threading.Thread(target=handle_client, args=(conn, addr))
        t.daemon = True
        t.start()

if __name__ == "__main__":
    start_ssh_honeypot()
