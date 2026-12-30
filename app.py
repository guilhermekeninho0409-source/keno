from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import threading
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import psutil
import webview
import educare
from flask import Flask, jsonify, request, render_template

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv("APPDATA", str(Path.home()))) / "KenoAutomation"
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "keno.db"
CONFIG = DATA / "settings.json"
app = Flask(__name__)

DEFAULT_CONFIG = {
    "github_repo": "",
    "backup_sources": [],
    "backup_folder": str(DATA / "backups"),
    "allowed_programs": {},
    "startup_enabled": True
}

def load_config():
    if not CONFIG.exists():
        CONFIG.write_text(json.dumps(DEFAULT_CONFIG, indent=2), encoding="utf-8")
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        return {**DEFAULT_CONFIG, **data}
    except (OSError, json.JSONDecodeError):
        return DEFAULT_CONFIG.copy()

def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS sql_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, sql_text TEXT NOT NULL,
            explanation TEXT DEFAULT '', created_at TEXT NOT NULL
        )""")

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/status")
def status():
    disk = psutil.disk_usage(str(Path.home().anchor or "/"))
    mem = psutil.virtual_memory()
    return jsonify({
        "cpu": psutil.cpu_percent(interval=0.15),
        "memory_percent": mem.percent,
        "memory_used_gb": round(mem.used / 1024**3, 1),
        "memory_total_gb": round(mem.total / 1024**3, 1),
        "disk_percent": disk.percent,
        "disk_free_gb": round(disk.free / 1024**3, 1),
        "time": datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    })

@app.get("/api/config")
def get_config():
    c = load_config()
    return jsonify({
        "github_repo": c["github_repo"],
        "backup_folder": c["backup_folder"],
        "backup_sources": c["backup_sources"],
        "allowed_programs": list(c["allowed_programs"].keys())
    })

@app.post("/api/config")
def save_config():
    incoming = request.get_json(force=True)
    c = load_config()
    for key in ("github_repo", "backup_folder", "backup_sources"):
        if key in incoming:
            c[key] = incoming[key]
    CONFIG.write_text(json.dumps(c, indent=2), encoding="utf-8")
    return jsonify({"ok": True})

@app.get("/api/github")
def github_status():
    c = load_config()
    repo = c["github_repo"].strip()
    if not repo:
        return jsonify({"configured": False, "message": "Configure o caminho local do repositório nas configurações."})
    path = Path(repo).expanduser()
    if not path.is_dir():
        return jsonify({"configured": True, "error": "Pasta do repositório não encontrada."}), 400
    try:
        branch = subprocess.run(["git", "-C", str(path), "branch", "--show-current"], capture_output=True, text=True, timeout=8)
        state = subprocess.run(["git", "-C", str(path), "status", "--short"], capture_output=True, text=True, timeout=8)
        return jsonify({"configured": True, "branch": branch.stdout.strip(), "changes": state.stdout.splitlines()[:30]})
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return jsonify({"configured": True, "error": "Git não encontrado ou demorou demais."}), 400

@app.get("/api/cleanup/preview")
def cleanup_preview():
    candidates = []
    temp_dirs = [Path(os.getenv("TEMP", "")), Path(os.getenv("LOCALAPPDATA", "")) / "Temp"]
    cutoff = time.time() - 7 * 86400
    for folder in temp_dirs:
        if not str(folder) or not folder.is_dir():
            continue
        for p in folder.iterdir():
            try:
                if p.is_file() and p.stat().st_mtime < cutoff:
                    candidates.append({"path": str(p), "size": p.stat().st_size})
            except OSError:
                pass
    return jsonify({"count": len(candidates), "size_mb": round(sum(x["size"] for x in candidates)/1024**2, 1),
                    "items": candidates[:100]})

@app.post("/api/cleanup/run")
def cleanup_run():
    data = request.get_json(force=True)
    selected = data.get("paths", [])
    allowed_roots = [Path(os.getenv("TEMP", "")).resolve(),
                     (Path(os.getenv("LOCALAPPDATA", "")) / "Temp").resolve()]
    deleted = 0
    for raw in selected:
        p = Path(raw)
        try:
            resolved = p.resolve()
            if not any(resolved.parent == root or root in resolved.parents for root in allowed_roots):
                continue
            if resolved.is_file() and resolved.stat().st_mtime < time.time() - 7 * 86400:
                resolved.unlink()
                deleted += 1
        except (OSError, ValueError):
            pass
    return jsonify({"deleted": deleted})

@app.post("/api/backup")
def backup():
    c = load_config()
    sources = [Path(x).expanduser() for x in c["backup_sources"]]
    sources = [p for p in sources if p.exists() and p.is_file()]
    if not sources:
        return jsonify({"error": "Adicione arquivos aos backup_sources nas configurações antes de executar."}), 400
    target = Path(c["backup_folder"]).expanduser()
    target.mkdir(parents=True, exist_ok=True)
    archive = target / f"keno-backup-{datetime.now():%Y%m%d-%H%M%S}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sources:
            z.write(p, p.name)
    return jsonify({"ok": True, "file": str(archive), "size_mb": round(archive.stat().st_size/1024**2, 2)})

@app.get("/api/sql")
def list_sql():
    with sqlite3.connect(DB) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute("SELECT * FROM sql_notes ORDER BY id DESC").fetchall()
    return jsonify([dict(x) for x in rows])

@app.post("/api/sql")
def add_sql():
    d = request.get_json(force=True)
    if not d.get("title") or not d.get("sql_text"):
        return jsonify({"error": "Título e SQL são obrigatórios."}), 400
    with sqlite3.connect(DB) as con:
        con.execute("INSERT INTO sql_notes(title,sql_text,explanation,created_at) VALUES(?,?,?,?)",
                    (d["title"], d["sql_text"], d.get("explanation", ""), datetime.now().isoformat(timespec="seconds")))
    return jsonify({"ok": True})

@app.post("/api/programs/launch")
def launch_program():
    name = request.get_json(force=True).get("name", "")
    programs = load_config()["allowed_programs"]
    command = programs.get(name)
    if not command:
        return jsonify({"error": "Programa não autorizado. Configure a lista permitida primeiro."}), 403
    try:
        subprocess.Popen(command, shell=False)
        return jsonify({"ok": True})
    except OSError as e:
        return jsonify({"error": str(e)}), 400

def start_server():
    app.run(host="127.0.0.1", port=8765, debug=False, use_reloader=False, threaded=True)

@app.get("/api/educare/status")
def educare_status():
    return jsonify(educare.get_status())

@app.post("/api/educare/credentials")
def educare_credentials():
    data = request.get_json(force=True)
    try:
        educare.save_credentials(data.get("username", ""), data.get("password", ""))
        return jsonify({"ok": True, "message": "Credenciais armazenadas no cofre de credenciais do Windows."})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400

@app.post("/api/educare/start")
def educare_start():
    educare.start()
    return jsonify({"ok": True, "message": "Automação do EduCare iniciada."})

if __name__ == "__main__":
    init_db()
    threading.Thread(target=start_server, daemon=True).start()
    webview.create_window("KENO AUTOMATION", "http://127.0.0.1:8765", width=1280, height=820, min_size=(980, 650))
    webview.start()
