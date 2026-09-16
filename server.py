import os, sys, hashlib, uuid, shutil, re, secrets, socket, threading, time, logging, subprocess, zipfile
import ipaddress
import urllib.request, json as jsonlib
from datetime import timedelta

from flask import Flask, jsonify, send_file, request, render_template, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract

from config import (BASE, TEMP, PB_W, PB_H, TESSERACT, OLLAMA_URL, OLLAMA_MODEL, INSTRUMENTS,
                     UDP_PORT, UDP_FIND_PORT, HTTP_PORT, WEB_AUTH_FILE, BACKUP_DIR, BACKUP_KEEP,
                     DB_PATH)
from database import get_db, init_db, sync_from_filesystem, REIHENFOLGE_ORDER

# ── Logging ──────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

pytesseract.pytesseract.tesseract_cmd = TESSERACT
app = Flask(__name__)

# ── Web-Login ────────────────────────────────────────────────────
# Schützt das Web-Interface (Admin-Routen) per Session-Login (eigene Login-Seite,
# kein Basic-Auth-Browser-Popup). PocketBook-Sync-Routen bleiben absichtlich offen
# (siehe PUBLIC_ENDPOINTS) — das Gerät schickt keine Zugangsdaten, und ein
# Passwortwechsel soll nicht jedes Gerät aussperren, bis es neu konfiguriert wird.

PUBLIC_ENDPOINTS = {
    "static",
    "login",
    "logout",
    "api_order",
    "api_list",
    "api_file",
    "api_sync_log",
    "api_geraete_instrumente",
}

def load_web_auth():
    """Gibt (username, password_hash, session_secret) zurück, oder (None, None, None)."""
    try:
        with open(WEB_AUTH_FILE, encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
        if len(lines) >= 3:
            return lines[0], lines[1], lines[2]
    except OSError:
        pass
    return None, None, None

def save_web_auth(username, password):
    """Neues Passwort speichern; erzeugt dabei auch ein neues Session-Secret
    (invalidiert bestehende Logins — gewolltes Verhalten bei Passwortwechsel)."""
    os.makedirs(os.path.dirname(WEB_AUTH_FILE), exist_ok=True)
    with open(WEB_AUTH_FILE, "w", encoding="utf-8") as f:
        f.write(username + "\n")
        f.write(generate_password_hash(password) + "\n")
        f.write(secrets.token_hex(32) + "\n")

app.secret_key = load_web_auth()[2] or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
)

@app.before_request
def require_web_login():
    if request.endpoint in PUBLIC_ENDPOINTS or request.endpoint is None:
        return
    username, _, _ = load_web_auth()
    if not username:
        msg = "Web-Login noch nicht eingerichtet — bitte 'python server.py --set-password' ausführen."
        if request.path.startswith("/api/"):
            return jsonify({"status": "error", "message": msg}), 503
        return msg, 503
    if session.get("authed"):
        return
    if request.path.startswith("/api/"):
        return jsonify({"status": "error", "message": "Nicht angemeldet"}), 401
    return redirect(url_for("login", next=request.path))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username, pw_hash, _ = load_web_auth()
        u = request.form.get("username", "")
        p = request.form.get("password", "")
        if username and u == username and pw_hash and check_password_hash(pw_hash, p):
            session.clear()
            session["authed"] = True
            session.permanent = True
            next_url = request.args.get("next") or url_for("index")
            if not next_url.startswith("/") or next_url.startswith("//"):
                next_url = url_for("index")
            return redirect(next_url)
        error = "Benutzername oder Passwort falsch."
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ── Helpers ───────────────────────────────────────────────────────

def file_hash(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def sanitize_name(name):
    for k, v in {'ä':'ae','ö':'oe','ü':'ue','ß':'ss','Ä':'Ae','Ö':'Oe','Ü':'Ue',' ':'_'}.items():
        name = name.replace(k, v)
    return name

def safe_path(base, *parts):
    """Join base + parts and reject any path that escapes base (path traversal guard)."""
    base_real = os.path.realpath(base)
    path = os.path.realpath(os.path.join(base, *parts))
    if path != base_real and not path.startswith(base_real + os.sep):
        raise ValueError(f"Path traversal attempt: {parts}")
    return path

def get_buch_id(conn, buch, create=False):
    row = conn.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,)).fetchone()
    if row:
        return row["id"]
    if create:
        conn.execute("INSERT OR IGNORE INTO marschbuecher (name) VALUES (?)", (buch,))
        conn.commit()
        return conn.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,)).fetchone()["id"]
    return None

def get_marsch_id(conn, buch_id, marsch, create=False):
    row = conn.execute("SELECT id FROM maersche WHERE buch_id=? AND name=?", (buch_id, marsch)).fetchone()
    if row:
        return row["id"]
    if create:
        conn.execute("INSERT OR IGNORE INTO maersche (buch_id, name) VALUES (?,?)", (buch_id, marsch))
        conn.commit()
        return conn.execute("SELECT id FROM maersche WHERE buch_id=? AND name=?", (buch_id, marsch)).fetchone()["id"]
    return None

def save_stimme(conn, marsch_id, instr, buch, marsch, seite, src_path):
    """Kopiert src_path nach BASE/instr/buch/marsch/seite_NN.png und trägt die Stimme in der DB ein.
    Gibt (dest_path, dest_file) zurück; wirft ValueError bei Path-Traversal."""
    dest_dir = safe_path(BASE, instr, buch, marsch)
    os.makedirs(dest_dir, exist_ok=True)
    dest_file = f"seite_{seite:02d}.png"
    dest_path = os.path.join(dest_dir, dest_file)
    shutil.copy2(src_path, dest_path)
    h = file_hash(dest_path)
    conn.execute("""
        INSERT INTO stimmen (marsch_id, instrument, datei_name, datei_pfad, seite, hash)
        VALUES (?,?,?,?,?,?)
        ON CONFLICT(marsch_id, instrument, datei_name)
        DO UPDATE SET datei_pfad=excluded.datei_pfad, seite=excluded.seite, hash=excluded.hash
    """, (marsch_id, instr, dest_file, dest_path, seite, h))
    return dest_path, dest_file

def instrument_folders():
    if not os.path.isdir(BASE):
        return []
    return [d for d in sorted(os.listdir(BASE)) if os.path.isdir(os.path.join(BASE, d))]

def pdf_to_pages(file_bytes, session_dir):
    """Convert PDF bytes to PNG pages. Returns list of filenames."""
    from pdf2image import convert_from_bytes
    pages = []
    for i, img in enumerate(convert_from_bytes(file_bytes, dpi=200)):
        name = f"seite_{i+1:02d}.png"
        img.save(os.path.join(session_dir, name), "PNG")
        pages.append(name)
    return pages

def fit_to_pocketbook(img):
    """Letterbox/pillarbox image to PocketBook 1680×1264 resolution."""
    img = img.convert("RGB")
    sw, sh = img.size
    sr, pr = sw / sh, PB_W / PB_H
    if abs(sr - pr) < 0.01:
        return img.resize((PB_W, PB_H), Image.LANCZOS)
    if sr > pr:
        nw, nh = PB_W, round(PB_W / sr)
        img = img.resize((nw, nh), Image.LANCZOS)
        canvas = Image.new("RGB", (PB_W, PB_H), (255, 255, 255))
        canvas.paste(img, (0, (PB_H - nh) // 2))
    else:
        nh, nw = PB_H, round(PB_H * sr)
        img = img.resize((nw, nh), Image.LANCZOS)
        canvas = Image.new("RGB", (PB_W, PB_H), (255, 255, 255))
        canvas.paste(img, ((PB_W - nw) // 2, 0))
    return canvas

# ── Routes: Marschbücher ─────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/buecher")
def api_buecher():
    conn = get_db()
    rows = conn.execute("SELECT name FROM marschbuecher ORDER BY name").fetchall()
    conn.close()
    return jsonify({"buecher": [r["name"] for r in rows]})

@app.route("/api/mkdir", methods=["POST"])
def api_mkdir():
    data  = request.json
    parts = [sanitize_name(p) for p in data.get("path","").strip("/").split("/")]
    conn  = get_db()
    try:
        if len(parts) == 1:
            conn.execute("INSERT OR IGNORE INTO marschbuecher (name) VALUES (?)", (parts[0],))
        elif len(parts) == 2:
            buch, marsch = parts
            conn.execute("INSERT OR IGNORE INTO marschbuecher (name) VALUES (?)", (buch,))
            buch_id = conn.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,)).fetchone()["id"]
            conn.execute("INSERT OR IGNORE INTO maersche (buch_id, name) VALUES (?,?)", (buch_id, marsch))
        conn.commit()
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

def _marsche_response(conn, buch_id):
    """Shared query for march list + display numbers (used by api_marsche + api_order)."""
    rows = conn.execute(f"""
        SELECT name, anzeigenummer FROM maersche WHERE buch_id=?
        ORDER BY {REIHENFOLGE_ORDER}
    """, (buch_id,)).fetchall()
    return jsonify({
        "marsche": [r["name"] for r in rows],
        "anzeigenummern": {r["name"]: r["anzeigenummer"] for r in rows},
    })

@app.route("/api/marsche/<buch>")
def api_marsche(buch):
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id:
        conn.close()
        return jsonify({"marsche": []})
    resp = _marsche_response(conn, buch_id)
    conn.close()
    return resp

@app.route("/api/order/<instrument>/<buch>")
def api_order(instrument, buch):
    """Separate Route von api_marsche, obwohl identische Logik: PocketBook ruft
    diese unauthentifiziert auf (siehe PUBLIC_ENDPOINTS), api_marsche braucht Login."""
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id:
        conn.close()
        return jsonify({"marsche": []})
    resp = _marsche_response(conn, buch_id)
    conn.close()
    return resp

@app.route("/api/marsch_anzeigenummer", methods=["POST"])
def api_marsch_anzeigenummer():
    data = request.json
    conn = get_db()
    try:
        buch_id = get_buch_id(conn, data.get("buch",""))
        if not buch_id:
            return jsonify({"status": "error", "message": "Buch nicht gefunden"})
        conn.execute("UPDATE maersche SET anzeigenummer=? WHERE buch_id=? AND name=?",
                     (data.get("anzeigenummer",""), buch_id, data.get("marsch","")))
        conn.commit()
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

@app.route("/api/marsche_reihenfolge", methods=["POST"])
def api_marsche_reihenfolge():
    data = request.json
    conn = get_db()
    try:
        buch_id = get_buch_id(conn, data.get("buch",""))
        if not buch_id:
            return jsonify({"status": "error", "message": "Buch nicht gefunden"})
        for i, marsch in enumerate(data.get("reihenfolge",[])):
            conn.execute("UPDATE maersche SET reihenfolge=? WHERE buch_id=? AND name=?", (i+1, buch_id, marsch))
        conn.commit()
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

@app.route("/api/overview/<buch>")
def api_overview(buch):
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id:
        conn.close()
        return jsonify({"marsche": []})
    rows = conn.execute(f"""
        SELECT m.name as marsch, s.instrument, COUNT(s.id) as anzahl
        FROM maersche m
        LEFT JOIN stimmen s ON s.marsch_id = m.id
        WHERE m.buch_id=?
        GROUP BY m.id, s.instrument
        ORDER BY {REIHENFOLGE_ORDER}
    """, (buch_id,)).fetchall()
    conn.close()
    marsche, order = {}, []
    for r in rows:
        if r["marsch"] not in marsche:
            marsche[r["marsch"]] = {"marsch": r["marsch"], "instrumente": [], "datei_count": 0}
            order.append(r["marsch"])
        if r["instrument"]:
            marsche[r["marsch"]]["instrumente"].append({"name": r["instrument"], "dateien": r["anzahl"]})
            marsche[r["marsch"]]["datei_count"] += r["anzahl"]
    return jsonify({"marsche": [marsche[m] for m in order]})

# ── Routes: Stimmen / Seiten ──────────────────────────────────────

@app.route("/api/stimmen/<buch>/<marsch>")
def api_stimmen(buch, marsch):
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id:
        conn.close()
        return jsonify({"instrumente": []})
    marsch_id = get_marsch_id(conn, buch_id, marsch)
    if not marsch_id:
        conn.close()
        return jsonify({"instrumente": []})
    rows = conn.execute("""
        SELECT instrument, COUNT(*) as dateien FROM stimmen
        WHERE marsch_id=? GROUP BY instrument ORDER BY instrument
    """, (marsch_id,)).fetchall()
    conn.close()
    return jsonify({"instrumente": [dict(r) for r in rows]})

@app.route("/api/seiten/<buch>/<marsch>/<instrument>")
def api_seiten(buch, marsch, instrument):
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id:
        conn.close()
        return jsonify({"seiten": []})
    marsch_id = get_marsch_id(conn, buch_id, marsch)
    if not marsch_id:
        conn.close()
        return jsonify({"seiten": []})
    rows = conn.execute("""
        SELECT datei_name, seite FROM stimmen
        WHERE marsch_id=? AND instrument=? ORDER BY seite ASC
    """, (marsch_id, instrument)).fetchall()
    conn.close()
    seiten = []
    for r in rows:
        try:
            mtime = int(os.path.getmtime(safe_path(BASE, instrument, buch, marsch, r["datei_name"])) * 1000)
        except (OSError, ValueError):
            mtime = 0
        seiten.append({
            "datei": r["datei_name"],
            "seite": r["seite"],
            "url": f"/api/noten_bild/{instrument}/{buch}/{marsch}/{r['datei_name']}?t={mtime}",
        })
    return jsonify({"seiten": seiten})

@app.route("/api/noten_bild/<instrument>/<buch>/<marsch>/<datei>")
def api_noten_bild(instrument, buch, marsch, datei):
    try:
        path = safe_path(BASE, instrument, buch, marsch, datei)
    except ValueError:
        return "Forbidden", 403
    if not os.path.exists(path):
        return "Not found", 404
    response = send_file(path, mimetype="image/png")
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# ── Routes: Delete ────────────────────────────────────────────────

@app.route("/api/delete_seite", methods=["POST"])
def api_delete_seite():
    data = request.json
    buch, marsch, instrument, datei = (
        data.get("buch",""), data.get("marsch",""), data.get("instrument",""), data.get("datei","")
    )
    if not all([buch, marsch, instrument, datei]):
        return jsonify({"status": "error", "message": "Fehlende Parameter"})
    try:
        path = safe_path(BASE, instrument, buch, marsch, datei)
        if os.path.exists(path):
            os.remove(path)
    except ValueError:
        return jsonify({"status": "error", "message": "Ungültiger Pfad"})
    conn = get_db()
    try:
        buch_id = get_buch_id(conn, buch)
        if buch_id:
            marsch_id = get_marsch_id(conn, buch_id, marsch)
            if marsch_id:
                conn.execute("DELETE FROM stimmen WHERE marsch_id=? AND instrument=? AND datei_name=?",
                             (marsch_id, instrument, datei))
                conn.commit()
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

@app.route("/api/delete", methods=["POST"])
def api_delete():
    data  = request.json
    dtype = data.get("type","")
    conn  = get_db()
    try:
        if dtype == "buch":
            name = data.get("name","")
            instrs = instrument_folders()
            if instrs:
                try:
                    safe_path(BASE, instrs[0], name)
                except ValueError:
                    return jsonify({"status": "error", "message": "Ungültiger Pfad"}), 400
            for instr in instrs:
                p = os.path.join(BASE, instr, name)
                if os.path.isdir(p):
                    shutil.rmtree(p)
            buch_id = get_buch_id(conn, name)
            if buch_id:
                conn.execute("DELETE FROM stimmen WHERE marsch_id IN (SELECT id FROM maersche WHERE buch_id=?)", (buch_id,))
                conn.execute("DELETE FROM maersche WHERE buch_id=?", (buch_id,))
                conn.execute("DELETE FROM marschbuecher WHERE id=?", (buch_id,))
        elif dtype == "marsch":
            buch, marsch = data.get("buch",""), data.get("marsch","")
            instrs = instrument_folders()
            if instrs:
                try:
                    safe_path(BASE, instrs[0], buch, marsch)
                except ValueError:
                    return jsonify({"status": "error", "message": "Ungültiger Pfad"}), 400
            for instr in instrs:
                p = os.path.join(BASE, instr, buch, marsch)
                if os.path.isdir(p):
                    shutil.rmtree(p)
            buch_id = get_buch_id(conn, buch)
            if buch_id:
                marsch_id = get_marsch_id(conn, buch_id, marsch)
                if marsch_id:
                    conn.execute("DELETE FROM stimmen WHERE marsch_id=?", (marsch_id,))
                    conn.execute("DELETE FROM maersche WHERE id=?", (marsch_id,))
        elif dtype == "stimme":
            buch, marsch, instrument = data.get("buch",""), data.get("marsch",""), data.get("instrument","")
            try:
                p = safe_path(BASE, instrument, buch, marsch)
            except ValueError:
                return jsonify({"status": "error", "message": "Ungültiger Pfad"}), 400
            if os.path.isdir(p):
                shutil.rmtree(p)
            buch_id = get_buch_id(conn, buch)
            if buch_id:
                marsch_id = get_marsch_id(conn, buch_id, marsch)
                if marsch_id:
                    conn.execute("DELETE FROM stimmen WHERE marsch_id=? AND instrument=?", (marsch_id, instrument))
        conn.commit()
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

# ── Routes: PocketBook Sync ───────────────────────────────────────

def device_allowed(serial, instrument):
    """Prüft, ob dem Gerät (Seriennummer) dieses Instrument im Web zugewiesen wurde."""
    if not serial:
        return False
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT 1 FROM geraete_instrumente WHERE seriennummer=? AND instrument=?",
            (serial, instrument)
        ).fetchone()
        return row is not None
    finally:
        conn.close()

@app.route("/api/list/<instrument>")
def api_list(instrument):
    if not device_allowed(request.args.get("device", ""), instrument):
        return jsonify({"status": "error", "message": "Instrument nicht zugewiesen", "files": []}), 403
    try:
        safe_path(BASE, instrument)
    except ValueError:
        return jsonify({"status": "error", "files": []})
    conn = get_db()
    try:
        rows = conn.execute("""
            SELECT mb.name as buch, m.name as marsch, s.datei_name, s.seite, s.hash
            FROM stimmen s
            JOIN maersche m ON m.id = s.marsch_id
            JOIN marschbuecher mb ON mb.id = m.buch_id
            WHERE s.instrument = ?
            ORDER BY mb.name, m.reihenfolge, m.name, s.seite
        """, (instrument,)).fetchall()
    finally:
        conn.close()
    files = [
        {"buch": r["buch"], "marsch": r["marsch"],
         "datei": r["datei_name"], "hash": r["hash"] or "", "seite": r["seite"]}
        for r in rows
    ]
    return jsonify({"status": "ok", "files": files})

@app.route("/api/file/<instrument>/<buch>/<marsch>/<datei>")
def api_file(instrument, buch, marsch, datei):
    if not device_allowed(request.args.get("device", ""), instrument):
        return "Forbidden", 403
    try:
        path = safe_path(BASE, instrument, buch, marsch, datei)
    except ValueError:
        return "Forbidden", 403
    if not os.path.exists(path):
        return "Not found", 404
    return send_file(path)

@app.route("/api/sync_log", methods=["POST"])
def api_sync_log():
    data       = request.json or {}
    serial     = data.get("geraet", "unbekannt")
    instrument = data.get("instrument", "")
    if not serial or serial == "undefined":
        serial = f"PB_{instrument}" if instrument else "PB_unbekannt"
    conn = get_db()
    try:
        conn.execute("""
            INSERT INTO geraete (seriennummer, instrument, letzter_sync)
            VALUES (?, ?, datetime('now'))
            ON CONFLICT(seriennummer, instrument) DO UPDATE SET letzter_sync=datetime('now')
        """, (serial, instrument))
        conn.commit()
    finally:
        conn.close()
    return jsonify({"status": "ok"})

@app.route("/api/geraete")
def api_geraete():
    conn = get_db()
    rows = conn.execute("""
        SELECT g.seriennummer, MAX(g.name) as name, MAX(g.letzter_sync) as letzter_sync
        FROM geraete g GROUP BY g.seriennummer ORDER BY g.seriennummer
    """).fetchall()
    result = []
    for r in rows:
        serial = r["seriennummer"]
        instrs = conn.execute(
            "SELECT instrument FROM geraete_instrumente WHERE seriennummer=? ORDER BY instrument",
            (serial,)
        ).fetchall()
        result.append({
            "seriennummer": serial,
            "name": r["name"],
            "letzter_sync": r["letzter_sync"],
            "instrumente": [i["instrument"] for i in instrs],
        })
    conn.close()
    return jsonify({"geraete": result})

@app.route("/api/geraete/<serial>/instrumente")
def api_geraete_instrumente(serial):
    conn = get_db()
    rows = conn.execute(
        "SELECT instrument FROM geraete_instrumente WHERE seriennummer=? ORDER BY instrument",
        (serial,)
    ).fetchall()
    conn.close()
    return jsonify({"instrumente": [r["instrument"] for r in rows]})

@app.route("/api/geraete/instrumente", methods=["POST"])
def api_geraete_instrumente_add():
    data   = request.json
    serial = data.get("seriennummer", "")
    instr  = data.get("instrument", "")
    if not serial or not instr:
        return jsonify({"status": "error", "message": "seriennummer und instrument erforderlich"}), 400
    if instr not in INSTRUMENTS:
        return jsonify({"status": "error", "message": "Unbekanntes Instrument"}), 400
    conn = get_db()
    conn.execute(
        "INSERT OR IGNORE INTO geraete_instrumente (seriennummer, instrument) VALUES (?,?)",
        (serial, instr)
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@app.route("/api/geraete/instrumente", methods=["DELETE"])
def api_geraete_instrumente_remove():
    data   = request.json
    serial = data.get("seriennummer", "")
    instr  = data.get("instrument", "")
    if not serial or not instr:
        return jsonify({"status": "error", "message": "seriennummer und instrument erforderlich"}), 400
    conn = get_db()
    conn.execute(
        "DELETE FROM geraete_instrumente WHERE seriennummer=? AND instrument=?",
        (serial, instr)
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@app.route("/api/geraete/rename", methods=["POST"])
def api_geraete_rename():
    data = request.json or {}
    conn = get_db()
    conn.execute("UPDATE geraete SET name=? WHERE seriennummer=?",
                 (data.get("name",""), data.get("seriennummer","")))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@app.route("/api/db_sync")
def api_db_sync():
    sync_from_filesystem()
    return jsonify({"status": "ok", "message": "Datenbank synchronisiert"})

# ── Routes: Bildeditor ────────────────────────────────────────────

@app.route("/api/editor/upload", methods=["POST"])
def editor_upload():
    file = request.files.get("file")
    if not file:
        return jsonify({"status": "error", "message": "Keine Datei"})
    sid = str(uuid.uuid4())
    sd  = os.path.join(TEMP, sid)
    os.makedirs(sd, exist_ok=True)
    try:
        if file.filename.lower().endswith(".pdf"):
            pages = pdf_to_pages(file.read(), sd)
        else:
            page_path = os.path.join(sd, "seite_01.png")
            Image.open(file).save(page_path, "PNG")
            pages = ["seite_01.png"]
        return jsonify({"status": "ok", "session_id": sid, "pages": pages})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route("/api/editor/upload_existing", methods=["POST"])
def editor_upload_existing():
    data = request.json
    instrument, buch, marsch, datei = (
        data.get("instrument",""), data.get("buch",""), data.get("marsch",""), data.get("datei","")
    )
    try:
        src = safe_path(BASE, instrument, buch, marsch, datei)
    except ValueError:
        return jsonify({"status": "error", "message": "Ungültiger Pfad"})
    if not os.path.exists(src):
        return jsonify({"status": "error", "message": "Datei nicht gefunden"})
    sid = str(uuid.uuid4())
    sd  = os.path.join(TEMP, sid)
    os.makedirs(sd, exist_ok=True)
    shutil.copy2(src, os.path.join(sd, datei))
    return jsonify({"status": "ok", "session_id": sid, "pages": [datei],
                    "instrument": instrument, "buch": buch, "marsch": marsch})

@app.route("/api/editor/preview/<session_id>/<filename>")
def editor_preview(session_id, filename):
    try:
        path = safe_path(TEMP, session_id, filename)
    except ValueError:
        return "Forbidden", 403
    if not os.path.exists(path):
        return "Not found", 404
    return send_file(path, mimetype="image/png")

@app.route("/api/editor/process", methods=["POST"])
def editor_process():
    data       = request.json
    session_id = data.get("session_id","")
    filename   = data.get("filename","")
    ops        = data.get("ops",{})
    try:
        src = safe_path(TEMP, session_id, filename)
    except ValueError:
        return jsonify({"status": "error", "message": "Ungültiger Pfad"})
    if not os.path.exists(src):
        return jsonify({"status": "error", "message": "Datei nicht gefunden"})

    img = Image.open(src)

    rotate = int(ops.get("rotate", 0))
    if rotate:
        img = img.rotate(-rotate, expand=True)

    crop = ops.get("crop")
    if crop:
        w, h = img.size
        box = (
            int(crop.get("left",  0.0) * w), int(crop.get("top",    0.0) * h),
            int(crop.get("right", 1.0) * w), int(crop.get("bottom", 1.0) * h),
        )
        if box[2] > box[0] and box[3] > box[1]:
            img = img.crop(box)

    brightness = float(ops.get("brightness", 1.0))
    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)

    contrast = float(ops.get("contrast", 1.0))
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)

    if ops.get("sharpen"):
        img = img.filter(ImageFilter.SHARPEN)

    if ops.get("bw"):
        threshold = int(ops.get("bw_threshold", 128))
        img = img.convert("L").point(lambda p: 255 if p > threshold else 0, "1").convert("RGB")

    img = fit_to_pocketbook(img)

    preview_name = "preview_" + filename
    try:
        out_path = safe_path(TEMP, session_id, preview_name)
    except ValueError:
        return jsonify({"status": "error", "message": "Ungültiger Pfad"}), 400
    img.save(out_path, "PNG")
    return jsonify({"status": "ok", "preview": preview_name})

@app.route("/api/editor/save", methods=["POST"])
def editor_save():
    data       = request.json
    session_id = data.get("session_id","")
    filename   = data.get("filename","")
    buch       = sanitize_name(data.get("buch",""))
    marsch     = sanitize_name(data.get("marsch",""))
    instr      = sanitize_name(data.get("instrument",""))
    seite      = int(data.get("seite", 1))

    if not all([buch, marsch, instr]):
        return jsonify({"status": "error", "message": "Fehlende Parameter"})

    try:
        preview  = safe_path(TEMP, session_id, "preview_" + filename)
        original = safe_path(TEMP, session_id, filename)
    except ValueError:
        return jsonify({"status": "error", "message": "Ungültiger Pfad"}), 400

    if os.path.exists(preview):
        src = preview
    elif os.path.exists(original):
        img = fit_to_pocketbook(Image.open(original))
        img.save(preview, "PNG")
        src = preview
    else:
        return jsonify({"status": "error", "message": "Datei nicht gefunden"})

    conn = get_db()
    try:
        buch_id   = get_buch_id(conn, buch, create=True)
        marsch_id = get_marsch_id(conn, buch_id, marsch, create=True)
        dest_path, dest_file = save_stimme(conn, marsch_id, instr, buch, marsch, seite, src)
        shutil.copy2(dest_path, original)
        if os.path.exists(preview):
            os.remove(preview)
        conn.commit()
        return jsonify({"status": "ok", "saved_as": dest_file})
    except ValueError:
        return jsonify({"status": "error", "message": "Ungültiger Pfad"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

@app.route("/api/editor/cleanup", methods=["POST"])
def editor_cleanup():
    session_id = (request.json or {}).get("session_id","")
    if not session_id:
        return jsonify({"status": "ok"})
    try:
        sd = safe_path(TEMP, session_id)
        if os.path.isdir(sd):
            shutil.rmtree(sd)
    except ValueError:
        pass
    return jsonify({"status": "ok"})

# ── KI Upload ─────────────────────────────────────────────────────

def normalize_ocr_text(text):
    text = re.sub(r'\bCorno\b',             'Horn',       text, flags=re.IGNORECASE)
    text = re.sub(r'\bCor\b\.?',            'Horn',       text, flags=re.IGNORECASE)
    text = re.sub(r'\bin\s+[EeFfBb]s?\b',  '',           text)
    text = re.sub(r'\bIV\b', '4', text)
    text = re.sub(r'\bIII\b','3', text)
    text = re.sub(r'\bII\b', '2', text)
    text = re.sub(r'\bI\b',  '1', text)
    text = re.sub(r'\bTrp\.?\b',    'Trompete',   text, flags=re.IGNORECASE)
    text = re.sub(r'\bPos\.?\b',    'Posaune',    text, flags=re.IGNORECASE)
    text = re.sub(r'\bKlar\.?\b',   'Klarinette', text, flags=re.IGNORECASE)
    text = re.sub(r'\bFl\.?\b',     'Floete',     text, flags=re.IGNORECASE)
    text = re.sub(r'\bHrn\.?\b',    'Horn',       text, flags=re.IGNORECASE)
    text = re.sub(r'\bTen\.?\b',    'Tenorhorn',  text, flags=re.IGNORECASE)
    text = re.sub(r'\bFluegel\b',   'Fluegelhorn',text, flags=re.IGNORECASE)
    text = re.sub(r'\bEuph\.?\b',   'Bariton',    text, flags=re.IGNORECASE)
    text = re.sub(r'\bPicc?\.?\b',  'Pikolo',     text, flags=re.IGNORECASE)
    return text.strip()

def analyze_page_ocr(image_path):
    try:
        enhanced = ImageEnhance.Contrast(Image.open(image_path).convert('L')).enhance(2.0)
        text = pytesseract.image_to_string(enhanced, lang='deu+eng', config='--psm 6').strip()
        if not text:
            text = pytesseract.image_to_string(enhanced, lang='deu+eng').strip()
        if not text:
            return 'UNKNOWN', 0.0

        text_normalized = normalize_ocr_text(text)
        log.info("OCR: %s", text_normalized[:200])

        prompt = (
            "Du analysierst eine Seite aus einem Blasmusik-Notenblatt.\n"
            f'Hier ist der extrahierte Text:\n\n"""{text_normalized}"""\n\n'
            "Welches Instrument und welche Stimme? Zahlen = Stimmnummer.\n"
            "Klarinette_Es NUR wenn explizit angegeben.\n\n"
            f"Antworte mit NUR EINEM dieser Werte:\n{', '.join(INSTRUMENTS)}, UNKNOWN"
        )

        req = urllib.request.Request(
            OLLAMA_URL,
            data=jsonlib.dumps({
                'model': OLLAMA_MODEL, 'prompt': prompt,
                'stream': False, 'options': {'temperature': 0.0, 'num_predict': 20},
            }).encode(),
            headers={'Content-Type': 'application/json'},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            answer = jsonlib.loads(resp.read()).get('response','').strip().split()[0].rstrip('.,;:')
        log.info("LLM: %s", answer)

        if answer in INSTRUMENTS:
            return answer, 0.9
        for instr in INSTRUMENTS:
            if instr.lower() == answer.lower():
                return instr, 0.9
        return 'UNKNOWN', 0.0
    except Exception as e:
        log.error("OCR/LLM error: %s", e)
        return 'UNKNOWN', 0.0

@app.route("/api/ki/analyze", methods=["POST"])
def ki_analyze():
    file   = request.files.get("file")
    buch   = sanitize_name(request.form.get("buch",""))
    marsch = sanitize_name(request.form.get("marsch",""))
    if not file or not buch or not marsch:
        return jsonify({"status": "error", "message": "Fehlende Parameter"})
    sid = str(uuid.uuid4())
    sd  = os.path.join(TEMP, sid)
    os.makedirs(sd, exist_ok=True)
    try:
        if file.filename.lower().endswith(".pdf"):
            pages = pdf_to_pages(file.read(), sd)
        else:
            p = os.path.join(sd, "seite_01.png")
            Image.open(file).save(p, "PNG")
            pages = ["seite_01.png"]
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

    results = [
        {"page": page, "instrument": instr, "confidence": conf,
         "preview_url": f"/api/editor/preview/{sid}/{page}"}
        for page in pages
        for instr, conf in [analyze_page_ocr(os.path.join(sd, page))]
    ]
    return jsonify({"status": "ok", "session_id": sid,
                    "buch": buch, "marsch": marsch, "pages": results})

@app.route("/api/ki/save", methods=["POST"])
def ki_save():
    data       = request.json
    session_id = data.get("session_id","")
    buch       = sanitize_name(data.get("buch",""))
    marsch     = sanitize_name(data.get("marsch",""))
    pages      = data.get("pages",[])
    seite_counter = {}
    saved, errors = 0, []
    conn = get_db()
    try:
        buch_id   = get_buch_id(conn, buch, create=True)
        marsch_id = get_marsch_id(conn, buch_id, marsch, create=True)
        for p in pages:
            page, instr = p.get("page",""), p.get("instrument","")
            if not instr or instr == "UNKNOWN" or not page:
                continue
            try:
                src = safe_path(TEMP, session_id, page)
            except ValueError:
                continue
            if not os.path.exists(src):
                errors.append(f"{page}: Datei nicht gefunden")
                continue
            seite_counter[instr] = seite_counter.get(instr, 0) + 1
            seite      = seite_counter[instr]
            try:
                save_stimme(conn, marsch_id, instr, buch, marsch, seite, src)
            except ValueError:
                errors.append(f"{page}: Ungültiges Instrument '{instr}'")
                continue
            saved += 1
        conn.commit()
        try:
            shutil.rmtree(safe_path(TEMP, session_id), ignore_errors=True)
        except ValueError:
            pass
        return jsonify({"status": "ok", "saved": saved, "errors": errors})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

# ── Backup ───────────────────────────────────────────────────────

def _run_backup():
    """Sichert noten.db + marschmusik/ als Zip nach BACKUP_DIR; behält die letzten BACKUP_KEEP."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    archive_base = os.path.join(BACKUP_DIR, f"tutti_backup_{stamp}")
    try:
        with zipfile.ZipFile(archive_base + ".zip", "w", zipfile.ZIP_DEFLATED) as zf:
            if os.path.exists(DB_PATH):
                zf.write(DB_PATH, os.path.basename(DB_PATH))
            for root, _, files in os.walk(BASE):
                for name in files:
                    full = os.path.join(root, name)
                    zf.write(full, os.path.join("marschmusik", os.path.relpath(full, BASE)))
        log.info("Backup erstellt: %s.zip", archive_base)
    except Exception as e:
        log.error("Backup fehlgeschlagen: %s", e)
        return

    backups = sorted(
        f for f in os.listdir(BACKUP_DIR)
        if f.startswith("tutti_backup_") and f.endswith(".zip")
    )
    for old in backups[:-BACKUP_KEEP]:
        try:
            os.remove(os.path.join(BACKUP_DIR, old))
        except OSError:
            pass

def _backup_loop():
    while True:
        _run_backup()
        time.sleep(24 * 3600)

# ── UDP Broadcast ─────────────────────────────────────────────────

def _get_interfaces():
    """Gibt Liste von (ip, broadcast) für alle aktiven Non-Loopback-Interfaces zurück.
    Parst ipconfig auf Windows (zuverlässiger als gethostbyname_ex, findet Hotspot-Interfaces).
    Berechnet subnet-directed broadcast — Android-Hotspots blockieren 255.255.255.255."""
    result = []
    try:
        out = subprocess.run(["ipconfig"], capture_output=True, text=True, timeout=3).stdout
        current_ip = None
        for line in out.splitlines():
            m_ip   = re.search(r"IPv4[^:]*:\s*([\d.]+)", line)
            m_mask = re.search(r"(?:Subnetzmaske|Subnet Mask)[^:]*:\s*([\d.]+)", line)
            if m_ip:
                current_ip = m_ip.group(1)
            if m_mask and current_ip:
                try:
                    net = ipaddress.IPv4Network(f"{current_ip}/{m_mask.group(1)}", strict=False)
                    result.append((current_ip, str(net.broadcast_address)))
                except Exception:
                    result.append((current_ip, "255.255.255.255"))
                current_ip = None
    except Exception:
        pass
    if not result:
        try:
            for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
                if not ip.startswith("127."):
                    result.append((ip, "255.255.255.255"))
        except Exception:
            pass
    return result

def _udp_broadcast():
    msg = f"TUTTI:{HTTP_PORT}".encode()
    while True:
        for ip, broadcast in _get_interfaces():
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.bind((ip, 0))
                sock.sendto(msg, (broadcast, UDP_PORT))
                log.debug("UDP broadcast: %s -> %s:%d", ip, broadcast, UDP_PORT)
            except Exception:
                pass
            finally:
                sock.close()
        time.sleep(2)

def _udp_discovery_listener():
    """Empfängt 'TUTTIFIND' vom PocketBook, antwortet per Unicast.
    Funktioniert auf Hotspots wo Server→Client-Broadcasts blockiert sind."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(('0.0.0.0', UDP_FIND_PORT))
    except Exception as e:
        log.warning("UDP discovery listener konnte nicht starten (Port %d): %s", UDP_FIND_PORT, e)
        sock.close()
        return
    log.info("UDP discovery listener auf Port %d", UDP_FIND_PORT)
    while True:
        try:
            data, addr = sock.recvfrom(32)
            if data.strip() == b'TUTTIFIND':
                reply = f"TUTTI:{HTTP_PORT}".encode()
                sock.sendto(reply, addr)
                log.info("Discovery: %s -> TUTTI:%d", addr[0], HTTP_PORT)
        except Exception:
            pass

# ── Entry Point ───────────────────────────────────────────────────

if __name__ == "__main__":
    if "--set-password" in sys.argv:
        import getpass
        username = input("Benutzername [kapellmeister]: ").strip() or "kapellmeister"
        pw1 = getpass.getpass("Neues Passwort: ")
        pw2 = getpass.getpass("Passwort wiederholen: ")
        if not pw1 or pw1 != pw2:
            print("Passwörter leer oder stimmen nicht überein — abgebrochen.")
            sys.exit(1)
        save_web_auth(username, pw1)
        print(f"Gespeichert in {WEB_AUTH_FILE}. Server neu starten, damit es wirkt.")
        sys.exit(0)

    from cheroot import wsgi
    init_db()
    if load_web_auth()[0] is None:
        log.warning("Kein Web-Login eingerichtet! Führe 'python server.py --set-password' aus.")
    threading.Thread(target=_udp_broadcast, daemon=True).start()
    threading.Thread(target=_udp_discovery_listener, daemon=True).start()
    threading.Thread(target=_backup_loop, daemon=True).start()
    log.info("Tutti-Server läuft auf Port %d (HTTP)", HTTP_PORT)
    for ip, _ in _get_interfaces():
        log.info("  → http://%s:%d", ip, HTTP_PORT)
    server = wsgi.Server(("0.0.0.0", HTTP_PORT), app, numthreads=4)
    server.start()
