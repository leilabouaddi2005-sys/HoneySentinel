import socket
import threading
import json
import os
from datetime import datetime

LOG_FILE = "logs/http_attempts.json"
HOST = "0.0.0.0"
PORT = 8080

os.makedirs("logs", exist_ok=True)

def log_attempt(ip, method, path, headers, body):
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "service": "HTTP",
        "ip": ip,
        "method": method,
        "path": path,
        "headers": headers,
        "body": body
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"[HTTP] {datetime.utcnow()} | {ip} → {method} {path}")

def handle_client(conn, addr):
    ip = addr[0]
    try:
        data = conn.recv(4096).decode(errors="ignore")
        lines = data.split("\r\n")
        
        if not lines:
            return
            
        # Parse request line
        request_line = lines[0].split(" ")
        method = request_line[0] if len(request_line) > 0 else "UNKNOWN"
        path   = request_line[1] if len(request_line) > 1 else "/"
        
        # Parse headers
        headers = {}
        body = ""
        in_body = False
        for line in lines[1:]:
            if line == "":
                in_body = True
                continue
            if in_body:
                body += line
            elif ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip()] = v.strip()
        
        log_attempt(ip, method, path, headers, body)
        
        # Fausse réponse — login panel
        response_body = """<html><head><title>Admin Login</title></head>
<body><h2>Administrator Login</h2>
<form method='POST'>
Username: <input name='user'><br>
Password: <input name='pass' type='password'><br>
<input type='submit' value='Login'>
</form></body></html>"""
        
        response = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: text/html\r\n"
            f"Content-Length: {len(response_body)}\r\n"
            "Server: Apache/2.4.41\r\n"
            "\r\n" + response_body
        )
        conn.send(response.encode())
    except Exception as e:
        print(f"[HTTP Error] {e}")
    finally:
        conn.close()

def start_http_honeypot():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(100)
    print(f"[*] HTTP Honeypot listening on port {PORT}...")
    
    while True:
        conn, addr = server.accept()
        t = threading.Thread(target=handle_client, args=(conn, addr))
        t.daemon = True
        t.start()

if __name__ == "__main__":
    start_http_honeypot()
