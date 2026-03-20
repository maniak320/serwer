#!/usr/bin/env python3
"""
MOD LOADER — Shared Server
Run: python server.py
Exposes REST API on port 7821
Anyone on the same network (or internet if port-forwarded) can sync mods.
"""

from flask import Flask, request, jsonify, send_from_directory, abort
from flask_cors import CORS
import os, json, hashlib, shutil
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
CORS(app)

BASE_DIR   = Path(__file__).parent / "server_data"
MODS_DIR   = BASE_DIR / "mods"
META_FILE  = BASE_DIR / "meta.json"
BASE_DIR.mkdir(exist_ok=True)
MODS_DIR.mkdir(exist_ok=True)

def load_meta():
    if META_FILE.exists():
        try: return json.loads(META_FILE.read_text())
        except: pass
    return {"mods": []}

def save_meta(m):
    META_FILE.write_text(json.dumps(m, indent=2))

def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()[:16]

# ── ROUTES ────────────────────────────────────────

@app.route("/api/mods", methods=["GET"])
def list_mods():
    meta = load_meta()
    return jsonify({"mods": meta["mods"], "count": len(meta["mods"])})

@app.route("/api/mods/upload", methods=["POST"])
def upload_mod():
    if "file" not in request.files:
        return jsonify({"error": "No file"}), 400
    f    = request.files["file"]
    name = request.form.get("name", f.filename)
    if not f.filename:
        return jsonify({"error": "Empty filename"}), 400

    dest = MODS_DIR / f.filename
    f.save(dest)
    size = dest.stat().st_size
    fh   = file_hash(dest)

    meta = load_meta()
    # update if exists
    meta["mods"] = [m for m in meta["mods"] if m["filename"] != f.filename]
    meta["mods"].append({
        "name":     name,
        "filename": f.filename,
        "size":     size,
        "hash":     fh,
        "uploaded": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "uploader": request.form.get("uploader", "unknown"),
    })
    save_meta(meta)
    return jsonify({"ok": True, "filename": f.filename, "hash": fh})

@app.route("/api/mods/<filename>", methods=["DELETE"])
def delete_mod(filename):
    meta = load_meta()
    before = len(meta["mods"])
    meta["mods"] = [m for m in meta["mods"] if m["filename"] != filename]
    if len(meta["mods"]) == before:
        return jsonify({"error": "Not found"}), 404
    save_meta(meta)
    fp = MODS_DIR / filename
    if fp.exists(): fp.unlink()
    return jsonify({"ok": True})

@app.route("/api/download/<filename>")
def download_mod(filename):
    if not (MODS_DIR / filename).exists():
        abort(404)
    return send_from_directory(str(MODS_DIR), filename, as_attachment=True)

@app.route("/api/ping")
def ping():
    meta = load_meta()
    return jsonify({"status": "ok", "mods": len(meta["mods"])})

if __name__ == "__main__":
    import socket
    hostname = socket.gethostname()
    try: local_ip = socket.gethostbyname(hostname)
    except: local_ip = "127.0.0.1"
    print(f"""
╔══════════════════════════════════════════╗
║        MOD LOADER SERVER v1.0            ║
╠══════════════════════════════════════════╣
║  Local:    http://127.0.0.1:7821         ║
║  Network:  http://{local_ip:<22}║
╚══════════════════════════════════════════╝
Wpisz IP serwera w launcherze aby połączyć.
""")
    app.run(host="0.0.0.0", port=7821, debug=False)
