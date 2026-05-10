from flask import Flask, render_template_string, jsonify
import json
import os
from datetime import datetime, UTC
from collections import Counter

app = Flask(__name__)

LOG_FILES = {
    "SSH":  "logs/ssh_attempts.json",
    "HTTP": "logs/http_attempts.json"
}

def load_logs():
    entries = []
    for service, path in LOG_FILES.items():
        if os.path.exists(path):
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            entries.append(json.loads(line))
                        except Exception:
                            pass
    entries.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return entries

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta http-equiv="refresh" content="5">
<title>HoneySentinel Dashboard</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&family=Orbitron:wght@700;900&display=swap');
  :root {
    --bg: #050a0e; --green: #00ff9d; --red: #ff2d55;
    --cyan: #00d4ff; --panel: rgba(0,255,157,0.04);
    --border: rgba(0,255,157,0.15); --dim: #4a6572;
  }
  * { margin:0; padding:0; box-sizing:border-box; }
  body { background:var(--bg); color:#c8d8e0; font-family:'Share Tech Mono',monospace; min-height:100vh; }
  header {
    border-bottom:1px solid var(--border);
    padding:20px 40px;
    display:flex; justify-content:space-between; align-items:center;
    background:rgba(5,10,14,0.9);
    position:sticky; top:0; z-index:100;
  }
  .logo { font-family:'Orbitron',monospace; font-size:1.3rem; font-weight:900; color:var(--green); letter-spacing:3px; }
  .logo span { color:var(--red); }
  .live { display:flex; align-items:center; gap:8px; font-size:0.7rem; letter-spacing:2px; color:var(--green); }
  .dot { width:8px; height:8px; background:var(--green); border-radius:50%; animation:pulse 1.5s infinite; }
  @keyframes pulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:0.4;transform:scale(0.6)} }

  .stats { display:grid; grid-template-columns:repeat(4,1fr); gap:2px; padding:24px 40px; }
  .stat-box {
    background:var(--panel); border:1px solid var(--border);
    padding:24px 28px; position:relative; overflow:hidden;
  }
  .stat-box::before { content:''; position:absolute; top:0; left:0; width:3px; height:100%; background:var(--green); }
  .stat-box.r::before { background:var(--red); }
  .stat-box.c::before { background:var(--cyan); }
  .stat-box.o::before { background:#ff6b35; }
  .stat-num { font-family:'Orbitron',monospace; font-size:2rem; font-weight:700; color:#fff; }
  .stat-label { font-size:0.6rem; letter-spacing:2px; color:var(--dim); margin-top:6px; text-transform:uppercase; }

  .content { display:grid; grid-template-columns:1fr 1fr; gap:2px; padding:0 40px 40px; }
  .panel { background:var(--panel); border:1px solid var(--border); }
  .panel-header {
    padding:16px 24px; border-bottom:1px solid var(--border);
    font-size:0.7rem; letter-spacing:3px; color:var(--green); text-transform:uppercase;
    display:flex; justify-content:space-between;
  }
  .panel-body { padding:0; max-height:420px; overflow-y:auto; }
  .panel-body::-webkit-scrollbar { width:4px; }
  .panel-body::-webkit-scrollbar-track { background:var(--bg); }
  .panel-body::-webkit-scrollbar-thumb { background:var(--border); }

  .log-row {
    padding:14px 24px; border-bottom:1px solid rgba(0,255,157,0.05);
    display:grid; grid-template-columns:140px 60px 1fr;
    gap:16px; align-items:center; font-size:0.68rem;
    transition:background 0.2s;
  }
  .log-row:hover { background:rgba(0,255,157,0.04); }
  .log-time { color:var(--dim); }
  .log-service {
    padding:2px 10px; text-align:center; font-size:0.6rem; letter-spacing:1px;
    border:1px solid;
  }
  .log-service.SSH { color:var(--red); border-color:rgba(255,45,85,0.3); }
  .log-service.HTTP { color:var(--cyan); border-color:rgba(0,212,255,0.3); }
  .log-ip { color:#fff; }
  .log-detail { color:var(--dim); font-size:0.62rem; margin-top:2px; }

  .ip-row {
    padding:12px 24px; border-bottom:1px solid rgba(0,255,157,0.05);
    display:flex; justify-content:space-between; align-items:center;
    font-size:0.7rem;
  }
  .ip-addr { color:#fff; }
  .ip-bar-wrap { flex:1; margin:0 16px; height:4px; background:rgba(0,255,157,0.1); }
  .ip-bar { height:100%; background:linear-gradient(90deg, var(--green), var(--cyan)); }
  .ip-count { color:var(--green); font-family:'Orbitron',monospace; font-size:0.75rem; }

  .empty { padding:40px; text-align:center; color:var(--dim); font-size:0.7rem; letter-spacing:2px; }
  .full-panel { grid-column:1/-1; }

  footer {
    border-top:1px solid var(--border); padding:16px 40px;
    display:flex; justify-content:space-between;
    font-size:0.6rem; letter-spacing:2px; color:var(--dim);
  }
</style>
</head>
<body>

<header>
  <div class="logo">HONEY<span>SENTINEL</span></div>
  <div class="live"><div class="dot"></div> LIVE MONITORING — Auto-refresh 5s</div>
  <div style="font-size:0.6rem;letter-spacing:2px;color:var(--dim)">{{ now }}</div>
</header>

<div class="stats">
  <div class="stat-box">
    <div class="stat-num">{{ total }}</div>
    <div class="stat-label">// Total Attempts</div>
  </div>
  <div class="stat-box r">
    <div class="stat-num">{{ ssh_count }}</div>
    <div class="stat-label">// SSH Attacks</div>
  </div>
  <div class="stat-box c">
    <div class="stat-num">{{ http_count }}</div>
    <div class="stat-label">// HTTP Attacks</div>
  </div>
  <div class="stat-box o">
    <div class="stat-num">{{ unique_ips }}</div>
    <div class="stat-label">// Unique IPs</div>
  </div>
</div>

<div class="content">

  <div class="panel" style="grid-column:1/-1">
    <div class="panel-header">
      <span>// Live Attack Feed</span>
      <span style="color:var(--dim)">dernières tentatives</span>
    </div>
    <div class="panel-body">
      {% if logs %}
        {% for log in logs[:50] %}
        <div class="log-row">
          <span class="log-time">{{ log.timestamp[:19].replace('T',' ') }}</span>
          <span class="log-service {{ log.service }}">{{ log.service }}</span>
          <div>
            <div class="log-ip">{{ log.ip }}</div>
            <div class="log-detail">
              {% if log.service == 'SSH' %}
                user: {{ log.get('username','?') }} | pass: {{ log.get('password','?') }}
              {% else %}
                {{ log.get('method','?') }} {{ log.get('path','/') }}
              {% endif %}
            </div>
          </div>
        </div>
        {% endfor %}
      {% else %}
        <div class="empty">[ WAITING FOR ATTACKERS... ]</div>
      {% endif %}
    </div>
  </div>

  <div class="panel">
    <div class="panel-header">
      <span>// Top Attacker IPs</span>
      <span style="color:var(--dim)">{{ unique_ips }} uniques</span>
    </div>
    <div class="panel-body">
      {% if top_ips %}
        {% for ip, count in top_ips %}
        <div class="ip-row">
          <span class="ip-addr">{{ ip }}</span>
          <div class="ip-bar-wrap">
            <div class="ip-bar" style="width:{{ [count * 100 // max_count, 100]|min }}%"></div>
          </div>
          <span class="ip-count">{{ count }}</span>
        </div>
        {% endfor %}
      {% else %}
        <div class="empty">[ NO DATA YET ]</div>
      {% endif %}
    </div>
  </div>

  <div class="panel">
    <div class="panel-header">
      <span>// Top Targeted Paths</span>
      <span style="color:var(--dim)">HTTP only</span>
    </div>
    <div class="panel-body">
      {% if top_paths %}
        {% for path, count in top_paths %}
        <div class="ip-row">
          <span class="ip-addr" style="font-size:0.65rem">{{ path[:30] }}</span>
          <div class="ip-bar-wrap">
            <div class="ip-bar" style="width:{{ [count * 100 // max_path, 100]|min }};background:linear-gradient(90deg,var(--cyan),var(--green))"></div>
          </div>
          <span class="ip-count" style="color:var(--cyan)">{{ count }}</span>
        </div>
        {% endfor %}
      {% else %}
        <div class="empty">[ NO HTTP DATA YET ]</div>
      {% endif %}
    </div>
  </div>

</div>

<footer>
  <span>HONEYSENTINEL v1.0 — by Leila</span>
  <span>Ports monitored: SSH:2222 · HTTP:8080</span>
  <span style="color:var(--green)">SYSTEM_ACTIVE</span>
</footer>

</body>
</html>
"""

@app.route("/")
def index():
    logs = load_logs()
    total = len(logs)
    ssh_count  = sum(1 for l in logs if l.get("service") == "SSH")
    http_count = sum(1 for l in logs if l.get("service") == "HTTP")
    
    all_ips  = [l.get("ip","?") for l in logs]
    top_ips  = Counter(all_ips).most_common(10)
    max_count = top_ips[0][1] if top_ips else 1
    unique_ips = len(set(all_ips))
    
    http_logs = [l for l in logs if l.get("service") == "HTTP"]
    paths     = [l.get("path","/") for l in http_logs]
    top_paths = Counter(paths).most_common(10)
    max_path  = top_paths[0][1] if top_paths else 1
    
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    
    return render_template_string(
        DASHBOARD_HTML,
        logs=logs, total=total,
        ssh_count=ssh_count, http_count=http_count,
        unique_ips=unique_ips, top_ips=top_ips,
        max_count=max_count, top_paths=top_paths,
        max_path=max_path, now=now
    )

@app.route("/api/logs")
def api_logs():
    return jsonify(load_logs())

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
