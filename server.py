from flask import Flask, jsonify, send_file, request, render_template
import os, hashlib, uuid, shutil, re, socket, threading, time
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
from database import get_db, init_db, sync_from_filesystem

app = Flask(__name__)
BASE = r"C:\tutti\marschmusik"
TEMP = r"C:\tutti\temp"
os.makedirs(TEMP, exist_ok=True)

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def file_hash(path):
    h = hashlib.md5()
    with open(path, "rb") as f: h.update(f.read())
    return h.hexdigest()

def sanitize_name(name):
    for k,v in {'\u00e4':'ae','\u00f6':'oe','\u00fc':'ue','\u00df':'ss','\u00c4':'Ae','\u00d6':'Oe','\u00dc':'Ue',' ':'_'}.items():
        name = name.replace(k,v)
    return name

def get_buch_id(conn, buch, create=False):
    row = conn.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,)).fetchone()
    if row: return row["id"]
    if create:
        conn.execute("INSERT OR IGNORE INTO marschbuecher (name) VALUES (?)", (buch,))
        conn.commit()
        return conn.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,)).fetchone()["id"]
    return None

def get_marsch_id(conn, buch_id, marsch, create=False):
    row = conn.execute("SELECT id FROM maersche WHERE buch_id=? AND name=?", (buch_id, marsch)).fetchone()
    if row: return row["id"]
    if create:
        conn.execute("INSERT OR IGNORE INTO maersche (buch_id, name) VALUES (?,?)", (buch_id, marsch))
        conn.commit()
        return conn.execute("SELECT id FROM maersche WHERE buch_id=? AND name=?", (buch_id, marsch)).fetchone()["id"]
    return None

def instrument_folders():
    if not os.path.isdir(BASE): return []
    return [d for d in sorted(os.listdir(BASE)) if os.path.isdir(os.path.join(BASE, d))]

# ─── Marschbücher ───────────────────────────────────────
@app.route("/")
def index():
    return render_template("index_new.html")

@app.route("/api/buecher")
def api_buecher():
    conn = get_db()
    rows = conn.execute("SELECT name FROM marschbuecher ORDER BY name").fetchall()
    conn.close()
    return jsonify({"buecher": [r["name"] for r in rows]})

@app.route("/api/mkdir", methods=["POST"])
def api_mkdir():
    data = request.json
    path = data.get("path","")
    parts = path.strip("/").split("/")
    parts = [sanitize_name(p) for p in parts]
    conn = get_db()
    try:
        if len(parts) == 1:
            # Marschbuch nur in DB anlegen, kein Ordner!
            name = parts[0]
            conn.execute("INSERT OR IGNORE INTO marschbuecher (name) VALUES (?)", (name,))
        elif len(parts) == 2:
            # Marsch anlegen — Ordner werden erst beim Upload erstellt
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

@app.route("/api/marsche/<buch>")
def api_marsche(buch):
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id: conn.close(); return jsonify({"marsche": []})
    rows = conn.execute("""
        SELECT name, anzeigenummer FROM maersche WHERE buch_id=?
        ORDER BY CASE WHEN reihenfolge=0 THEN 999999 ELSE reihenfolge END ASC, name ASC
    """, (buch_id,)).fetchall()
    conn.close()
    return jsonify({"marsche": [r["name"] for r in rows],
                   "anzeigenummern": {r["name"]: r["anzeigenummer"] for r in rows}})

@app.route("/api/marsch_anzeigenummer", methods=["POST"])
def api_marsch_anzeigenummer():
    data = request.json
    buch = data.get("buch","")
    marsch = data.get("marsch","")
    anzeigenummer = data.get("anzeigenummer","")
    conn = get_db()
    try:
        buch_id = get_buch_id(conn, buch)
        if not buch_id: return jsonify({"status":"error","message":"Buch nicht gefunden"})
        conn.execute("UPDATE maersche SET anzeigenummer=? WHERE buch_id=? AND name=?",
                     (anzeigenummer, buch_id, marsch))
        conn.commit()
        return jsonify({"status":"ok"})
    except Exception as e: return jsonify({"status":"error","message":str(e)})
    finally: conn.close()


@app.route("/api/marsche_reihenfolge", methods=["POST"])
def api_marsche_reihenfolge():
    data = request.json
    buch = data.get("buch","")
    reihenfolge = data.get("reihenfolge",[])
    conn = get_db()
    try:
        buch_id = get_buch_id(conn, buch)
        if not buch_id: return jsonify({"status": "error", "message": "Buch nicht gefunden"})
        for i, marsch in enumerate(reihenfolge):
            conn.execute("UPDATE maersche SET reihenfolge=? WHERE buch_id=? AND name=?", (i+1, buch_id, marsch))
        conn.commit()
        return jsonify({"status": "ok"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)})
    finally: conn.close()

@app.route("/api/overview/<buch>")
def api_overview(buch):
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id: conn.close(); return jsonify({"marsche": []})
    rows = conn.execute("""
        SELECT m.name as marsch, s.instrument, COUNT(s.id) as anzahl
        FROM maersche m
        LEFT JOIN stimmen s ON s.marsch_id = m.id
        WHERE m.buch_id=?
        GROUP BY m.id, s.instrument
        ORDER BY CASE WHEN m.reihenfolge=0 THEN 999999 ELSE m.reihenfolge END ASC, m.name ASC
    """, (buch_id,)).fetchall()
    conn.close()
    marsche = {}; order = []
    for r in rows:
        if r["marsch"] not in marsche:
            marsche[r["marsch"]] = {"marsch": r["marsch"], "instrumente": [], "datei_count": 0}
            order.append(r["marsch"])
        if r["instrument"]:
            marsche[r["marsch"]]["instrumente"].append({"name": r["instrument"], "dateien": r["anzahl"]})
            marsche[r["marsch"]]["datei_count"] += r["anzahl"]
    return jsonify({"marsche": [marsche[m] for m in order]})

# ─── Upload ──────────────────────────────────────────────
@app.route("/api/upload", methods=["POST"])
def api_upload():
    buch   = sanitize_name(request.form.get("buch",""))
    marsch = sanitize_name(request.form.get("marsch",""))
    instr  = request.form.get("instrument","")
    file   = request.files.get("file")
    if not all([buch, marsch, instr, file]):
        return jsonify({"status": "error", "message": "Fehlende Parameter"})
    safe_filename = sanitize_name(os.path.splitext(file.filename)[0]) + os.path.splitext(file.filename)[1].lower()
    # Neue Struktur: BASE/instrument/buch/marsch/datei
    dest = os.path.join(BASE, instr, buch, marsch)
    os.makedirs(dest, exist_ok=True)
    filepath = os.path.join(dest, safe_filename)
    file.save(filepath)
    h = file_hash(filepath)
    conn = get_db()
    try:
        buch_row = conn.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,)).fetchone()
        if not buch_row:
            conn.execute("INSERT OR IGNORE INTO marschbuecher (name) VALUES (?)", (buch,))
            conn.commit()
            buch_row = conn.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,)).fetchone()
        marsch_row = conn.execute("SELECT id FROM maersche WHERE buch_id=? AND name=?", (buch_row["id"], marsch)).fetchone()
        if not marsch_row:
            conn.execute("INSERT OR IGNORE INTO maersche (buch_id, name) VALUES (?,?)", (buch_row["id"], marsch))
            conn.commit()
            marsch_row = conn.execute("SELECT id FROM maersche WHERE buch_id=? AND name=?", (buch_row["id"], marsch)).fetchone()
        # Seite bestimmen
        seite = conn.execute("SELECT COUNT(*) as n FROM stimmen WHERE marsch_id=? AND instrument=?", (marsch_row["id"], instr)).fetchone()["n"] + 1
        conn.execute("""
            INSERT OR REPLACE INTO stimmen (marsch_id, instrument, datei_name, datei_pfad, seite, hash)
            VALUES (?,?,?,?,?,?)
        """, (marsch_row["id"], instr, file.filename, filepath, seite, h))
        conn.commit()
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

# ─── Sync API für PocketBook ─────────────────────────────
@app.route("/api/list/<instrument>")
def api_list(instrument):
    """PocketBook fragt welche Dateien es fuer sein Instrument gibt"""
    # Neue Struktur: BASE/instrument/buch/marsch/datei
    instr_path = os.path.join(BASE, instrument)
    files = []
    if os.path.isdir(instr_path):
        for buch in sorted(os.listdir(instr_path)):
            buch_path = os.path.join(instr_path, buch)
            if not os.path.isdir(buch_path): continue
            for marsch in sorted(os.listdir(buch_path)):
                marsch_path = os.path.join(buch_path, marsch)
                if not os.path.isdir(marsch_path): continue
                for datei in sorted(os.listdir(marsch_path)):
                    if not datei.lower().endswith(('.png','.jpg','.jpeg')): continue
                    full = os.path.join(marsch_path, datei)
                    files.append({
                        "buch": buch,
                        "marsch": marsch,
                        "datei": datei,
                        "hash": file_hash(full),
                        "seite": len(files)+1
                    })
    return jsonify({"status": "ok", "files": files})

@app.route("/api/file/<instrument>/<buch>/<marsch>/<datei>")
def api_file(instrument, buch, marsch, datei):
    """PocketBook laedt eine Datei herunter"""
    # Neue Struktur: BASE/instrument/buch/marsch/datei
    path = os.path.join(BASE, instrument, buch, marsch, datei)
    if not os.path.exists(path):
        # Fallback alte Struktur
        path = os.path.join(BASE, buch, marsch, instrument, datei)
    if not os.path.exists(path):
        return "Not found", 404
    return send_file(path)

@app.route("/api/order/<instrument>/<buch>")
def api_order(instrument, buch):
    """Gibt die Marsch-Reihenfolge und Anzeigenummern fuer ein Buch zurueck"""
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id: conn.close(); return jsonify({"marsche": []})
    rows = conn.execute("""
        SELECT name, anzeigenummer FROM maersche WHERE buch_id=?
        ORDER BY CASE WHEN reihenfolge=0 THEN 999999 ELSE reihenfolge END ASC, name ASC
    """, (buch_id,)).fetchall()
    conn.close()
    return jsonify({"marsche": [r["name"] for r in rows],
                   "anzeigenummern": {r["name"]: r["anzeigenummer"] for r in rows}})


@app.route("/api/stimmen/<buch>/<marsch>")
def api_stimmen(buch, marsch):
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id: conn.close(); return jsonify({"instrumente": []})
    marsch_id = get_marsch_id(conn, buch_id, marsch)
    if not marsch_id: conn.close(); return jsonify({"instrumente": []})
    rows = conn.execute("""
        SELECT instrument, COUNT(*) as dateien FROM stimmen
        WHERE marsch_id=? GROUP BY instrument ORDER BY instrument
    """, (marsch_id,)).fetchall()
    conn.close()
    return jsonify({"instrumente": [dict(r) for r in rows]})

@app.route("/api/delete_seite", methods=["POST"])
def api_delete_seite():
    data      = request.json
    buch      = data.get("buch","")
    marsch    = data.get("marsch","")
    instrument= data.get("instrument","")
    datei     = data.get("datei","")
    if not all([buch, marsch, instrument, datei]):
        return jsonify({"status":"error","message":"Fehlende Parameter"})
    # Datei loeschen
    path = os.path.join(BASE, instrument, buch, marsch, datei)
    if os.path.exists(path):
        os.remove(path)
    # DB-Eintrag loeschen
    conn = get_db()
    try:
        buch_id = get_buch_id(conn, buch)
        if buch_id:
            marsch_id = get_marsch_id(conn, buch_id, marsch)
            if marsch_id:
                conn.execute("DELETE FROM stimmen WHERE marsch_id=? AND instrument=? AND datei_name=?",
                             (marsch_id, instrument, datei))
                conn.commit()
        return jsonify({"status":"ok"})
    except Exception as e: return jsonify({"status":"error","message":str(e)})
    finally: conn.close()


@app.route("/api/seiten/<buch>/<marsch>/<instrument>")
def api_seiten(buch, marsch, instrument):
    conn = get_db()
    buch_id = get_buch_id(conn, buch)
    if not buch_id: conn.close(); return jsonify({"seiten": []})
    marsch_id = get_marsch_id(conn, buch_id, marsch)
    if not marsch_id: conn.close(); return jsonify({"seiten": []})
    rows = conn.execute("""
        SELECT datei_name, seite FROM stimmen
        WHERE marsch_id=? AND instrument=? ORDER BY seite ASC
    """, (marsch_id, instrument)).fetchall()
    conn.close()
    seiten = [{"datei": r["datei_name"], "seite": r["seite"],
               "url": f"/api/noten_bild/{instrument}/{buch}/{marsch}/{r['datei_name']}?t={int(os.path.getmtime(os.path.join(BASE, instrument, buch, marsch, r['datei_name'])) * 1000) if os.path.exists(os.path.join(BASE, instrument, buch, marsch, r['datei_name'])) else 0}"} for r in rows]
    return jsonify({"seiten": seiten})

@app.route("/api/noten_bild/<instrument>/<buch>/<marsch>/<datei>")
def api_noten_bild(instrument, buch, marsch, datei):
    path = os.path.join(BASE, instrument, buch, marsch, datei)
    if not os.path.exists(path): return "Not found", 404
    response = send_file(path, mimetype="image/png")
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.route("/api/delete", methods=["POST"])
def api_delete():
    data  = request.json
    dtype = data.get("type","")
    conn  = get_db()
    try:
        if dtype == "buch":
            name = data.get("name","")
            for instr in instrument_folders():
                p = os.path.join(BASE, instr, name)
                if os.path.isdir(p): shutil.rmtree(p)
            buch_id = get_buch_id(conn, name)
            if buch_id:
                conn.execute("DELETE FROM stimmen WHERE marsch_id IN (SELECT id FROM maersche WHERE buch_id=?)", (buch_id,))
                conn.execute("DELETE FROM maersche WHERE buch_id=?", (buch_id,))
                conn.execute("DELETE FROM marschbuecher WHERE id=?", (buch_id,))
        elif dtype == "marsch":
            buch, marsch = data.get("buch",""), data.get("marsch","")
            for instr in instrument_folders():
                p = os.path.join(BASE, instr, buch, marsch)
                if os.path.isdir(p): shutil.rmtree(p)
            buch_id = get_buch_id(conn, buch)
            if buch_id:
                marsch_id = get_marsch_id(conn, buch_id, marsch)
                if marsch_id:
                    conn.execute("DELETE FROM stimmen WHERE marsch_id=?", (marsch_id,))
                    conn.execute("DELETE FROM maersche WHERE id=?", (marsch_id,))
        elif dtype == "stimme":
            buch, marsch, instrument = data.get("buch",""), data.get("marsch",""), data.get("instrument","")
            p = os.path.join(BASE, instrument, buch, marsch)
            if os.path.isdir(p): shutil.rmtree(p)
            buch_id = get_buch_id(conn, buch)
            if buch_id:
                marsch_id = get_marsch_id(conn, buch_id, marsch)
                if marsch_id:
                    conn.execute("DELETE FROM stimmen WHERE marsch_id=? AND instrument=?", (marsch_id, instrument))
        conn.commit()
        return jsonify({"status": "ok"})
    except Exception as e: return jsonify({"status": "error", "message": str(e)})
    finally: conn.close()

@app.route("/api/sync_log", methods=["POST"])
def api_sync_log():
    data       = request.json
    print("Sync-Log empfangen:", data)  # Debug
    serial     = data.get("geraet","unbekannt")
    instrument = data.get("instrument","unbekannt")
    if not serial or serial == "undefined":
        serial = "PB_" + instrument
    conn = get_db()
    conn.execute("""
        INSERT OR REPLACE INTO geraete (seriennummer, instrument, letzter_sync)
        VALUES (?, ?, datetime('now'))
    """, (serial, instrument))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@app.route("/api/geraete/rename", methods=["POST"])
def api_geraete_rename():
    data   = request.json
    serial = data.get("seriennummer","")
    name   = data.get("name","")
    conn = get_db()
    conn.execute("UPDATE geraete SET name=? WHERE seriennummer=?", (name, serial))
    conn.commit()
    conn.close()
    return jsonify({"status": "ok"})

@app.route("/api/geraete")
def api_geraete():
    conn = get_db()
    rows = conn.execute("""
        SELECT seriennummer,
               MAX(name) as name,
               GROUP_CONCAT(instrument, ', ') as instrumente,
               MAX(letzter_sync) as letzter_sync
        FROM geraete
        GROUP BY seriennummer
        ORDER BY seriennummer
    """).fetchall()
    conn.close()
    return jsonify({"geraete": [dict(r) for r in rows]})

@app.route("/api/db_sync")
def api_db_sync():
    """Dateisystem mit Datenbank synchronisieren"""
    sync_from_filesystem()
    return jsonify({"status": "ok", "message": "Datenbank synchronisiert"})

# ─── Bildeditor ─────────────────────────────────────────

@app.route("/api/editor/upload", methods=["POST"])
def editor_upload():
    """Datei temporaer hochladen und in Seiten aufteilen"""
    file = request.files.get("file")
    if not file:
        return jsonify({"status": "error", "message": "Keine Datei"})

    session_id = str(uuid.uuid4())
    session_dir = os.path.join(TEMP, session_id)
    os.makedirs(session_dir, exist_ok=True)

    filename = file.filename.lower()
    pages = []

    if filename.endswith(".pdf"):
        # PDF in Seiten aufteilen
        try:
            from pdf2image import convert_from_bytes
            images = convert_from_bytes(file.read(), dpi=200)
            for i, img in enumerate(images):
                page_path = os.path.join(session_dir, f"seite_{i+1:02d}.png")
                img.save(page_path, "PNG")
                pages.append(f"seite_{i+1:02d}.png")
        except Exception as e:
            return jsonify({"status": "error", "message": f"PDF Fehler: {str(e)}"})
    else:
        # Einzelbild direkt speichern
        page_path = os.path.join(session_dir, "seite_01.png")
        img = Image.open(file)
        img.save(page_path, "PNG")
        pages.append("seite_01.png")

    return jsonify({"status": "ok", "session_id": session_id, "pages": pages})


@app.route("/api/editor/upload_existing", methods=["POST"])
def editor_upload_existing():
    """Bestehende Notenseite in den Editor laden"""
    data       = request.json
    instrument = data.get("instrument","")
    buch       = data.get("buch","")
    marsch     = data.get("marsch","")
    datei      = data.get("datei","")
    src = os.path.join(BASE, instrument, buch, marsch, datei)
    if not os.path.exists(src):
        return jsonify({"status":"error","message":"Datei nicht gefunden"})
    sid = str(uuid.uuid4())
    sd  = os.path.join(TEMP, sid)
    os.makedirs(sd, exist_ok=True)
    shutil.copy2(src, os.path.join(sd, datei))
    return jsonify({"status":"ok","session_id":sid,"pages":[datei],
                   "instrument":instrument,"buch":buch,"marsch":marsch})


@app.route("/api/editor/preview/<session_id>/<filename>")
def editor_preview(session_id, filename):
    """Vorschaubild einer Seite liefern"""
    path = os.path.join(TEMP, session_id, filename)
    if not os.path.exists(path):
        return "Not found", 404
    return send_file(path, mimetype="image/png")


@app.route("/api/editor/process", methods=["POST"])
def editor_process():
    """Seite bearbeiten und neue Vorschau liefern"""
    data = request.json
    session_id = data.get("session_id", "")
    filename   = data.get("filename", "")
    ops        = data.get("ops", {})

    src = os.path.join(TEMP, session_id, filename)
    if not os.path.exists(src):
        return jsonify({"status": "error", "message": "Datei nicht gefunden"})

    img = Image.open(src)

    # Drehen
    rotate = int(ops.get("rotate", 0))
    if rotate != 0:
        img = img.rotate(-rotate, expand=True)

    # Zuschneiden (Werte 0.0-1.0 relativ zur Bildgroesse)
    crop = ops.get("crop")
    if crop:
        w, h = img.size
        left   = int(crop.get("left",   0.0) * w)
        top    = int(crop.get("top",    0.0) * h)
        right  = int(crop.get("right",  1.0) * w)
        bottom = int(crop.get("bottom", 1.0) * h)
        if right > left and bottom > top:
            img = img.crop((left, top, right, bottom))

    # Helligkeit
    brightness = float(ops.get("brightness", 1.0))
    if brightness != 1.0:
        img = ImageEnhance.Brightness(img).enhance(brightness)

    # Kontrast
    contrast = float(ops.get("contrast", 1.0))
    if contrast != 1.0:
        img = ImageEnhance.Contrast(img).enhance(contrast)

    # Schaerfen
    if ops.get("sharpen"):
        img = img.filter(ImageFilter.SHARPEN)

    # Schwarz/Weiss
    if ops.get("bw"):
        threshold = int(ops.get("bw_threshold", 128))
        img = img.convert("L")
        img = img.point(lambda p: 255 if p > threshold else 0, "1")
        img = img.convert("RGB")

    # PocketBook Format: 1680x1264 Querformat mit Letterboxing nur wenn noetig
    PB_W, PB_H = 1680, 1264
    img = img.convert("RGB")
    src_w, src_h = img.size
    src_ratio = src_w / src_h
    pb_ratio  = PB_W / PB_H

    if abs(src_ratio - pb_ratio) < 0.01:
        # Verhaeltnis passt genau -> nur skalieren
        img = img.resize((PB_W, PB_H), Image.LANCZOS)
    elif src_ratio > pb_ratio:
        # Bild zu breit -> auf Breite skalieren, oben/unten auffuellen
        new_w = PB_W
        new_h = round(PB_W / src_ratio)
        img = img.resize((new_w, new_h), Image.LANCZOS)
        canvas = Image.new("RGB", (PB_W, PB_H), (255, 255, 255))
        y = (PB_H - new_h) // 2
        canvas.paste(img, (0, y))
        img = canvas
    else:
        # Bild zu hoch -> auf Hoehe skalieren, links/rechts auffuellen
        new_h = PB_H
        new_w = round(PB_H * src_ratio)
        img = img.resize((new_w, new_h), Image.LANCZOS)
        canvas = Image.new("RGB", (PB_W, PB_H), (255, 255, 255))
        x = (PB_W - new_w) // 2
        canvas.paste(img, (x, 0))
        img = canvas

    # Bearbeitetes Bild als Preview speichern
    preview_name = "preview_" + filename
    preview_path = os.path.join(TEMP, session_id, preview_name)
    img.save(preview_path, "PNG")
    print(f"Preview gespeichert: {preview_path} ({os.path.getsize(preview_path)} bytes)")
    return jsonify({"status": "ok", "preview": preview_name})


@app.route("/api/editor/save", methods=["POST"])
def editor_save():
    """Bearbeitete Seite endgueltig speichern"""
    data       = request.json
    session_id = data.get("session_id", "")
    filename   = data.get("filename", "")
    buch       = sanitize_name(data.get("buch", ""))
    marsch     = sanitize_name(data.get("marsch", ""))
    instr      = data.get("instrument", "")
    seite      = int(data.get("seite", 1))

    if not all([buch, marsch, instr]):
        return jsonify({"status": "error", "message": "Fehlende Parameter"})

    preview  = os.path.join(TEMP, session_id, "preview_" + filename)
    original = os.path.join(TEMP, session_id, filename)

    print(f"editor_save: preview exists={os.path.exists(preview)}, original exists={os.path.exists(original)}")

    if os.path.exists(preview):
        src = preview
        print(f"  -> Speichere Preview ({os.path.getsize(preview)} bytes)")
    elif os.path.exists(original):
        # Kein preview vorhanden - Original ins PB-Format konvertieren
        img = Image.open(original).convert("RGB")
        PB_W, PB_H = 1680, 1264
        sw, sh = img.size
        sr, pr = sw/sh, PB_W/PB_H
        if abs(sr-pr) < 0.01:
            img = img.resize((PB_W, PB_H), Image.LANCZOS)
        elif sr > pr:
            nw, nh = PB_W, round(PB_W/sr)
            img = img.resize((nw,nh), Image.LANCZOS)
            c = Image.new("RGB",(PB_W,PB_H),(255,255,255)); c.paste(img,(0,(PB_H-nh)//2)); img=c
        else:
            nh, nw = PB_H, round(PB_H*sr)
            img = img.resize((nw,nh), Image.LANCZOS)
            c = Image.new("RGB",(PB_W,PB_H),(255,255,255)); c.paste(img,((PB_W-nw)//2,0)); img=c
        img.save(preview, "PNG")
        src = preview
        print(f"  -> Original konvertiert und als Preview gespeichert")
    else:
        return jsonify({"status": "error", "message": "Datei nicht gefunden"})

    dest_dir  = os.path.join(BASE, instr, buch, marsch)
    os.makedirs(dest_dir, exist_ok=True)
    dest_file = f"seite_{seite:02d}.png"
    dest_path = os.path.join(dest_dir, dest_file)
    shutil.copy2(src, dest_path)
    print(f"  -> Gespeichert nach {dest_path} ({os.path.getsize(dest_path)} bytes)")

    # Gespeicherte Version als neues Original setzen
    shutil.copy2(dest_path, original)
    if os.path.exists(preview):
        os.remove(preview)

    h = file_hash(dest_path)
    conn = get_db()
    try:
        buch_id   = get_buch_id(conn, buch, create=True)
        marsch_id = get_marsch_id(conn, buch_id, marsch, create=True)
        conn.execute("""
            INSERT OR REPLACE INTO stimmen (marsch_id, instrument, datei_name, datei_pfad, seite, hash)
            VALUES (?,?,?,?,?,?)
        """, (marsch_id, instr, dest_file, dest_path, seite, h))
        conn.commit()
        return jsonify({"status": "ok", "saved_as": dest_file})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()

@app.route("/api/editor/cleanup", methods=["POST"])
def editor_cleanup():
    """Temporaere Dateien loeschen"""
    session_id = request.json.get("session_id", "")
    session_dir = os.path.join(TEMP, session_id)
    if os.path.isdir(session_dir):
        shutil.rmtree(session_dir)
    return jsonify({"status": "ok"})


# ── KI-Upload (Tesseract OCR) ──────────────────────────────────

def normalize_ocr_text(text):
    """Normalisiert OCR-Text vor LLM-Analyse - ersetzt Abkuerzungen durch eindeutige Begriffe"""
    import re
    # Corno/Cor -> Horn (mit Stimmnummer)
    text = re.sub(r'\bCorno\b', 'Horn', text, flags=re.IGNORECASE)
    text = re.sub(r'\bCor\b\.?', 'Horn', text, flags=re.IGNORECASE)
    # Tonarten entfernen - "in Es", "in F", "in B" verwirren das LLM
    text = re.sub(r'\bin\s+[EeFfBb]s?\b', '', text)
    # Roemische Ziffern -> arabisch (nur I-IV am Ende einer Zeile oder gefolgt von Leerzeichen)
    text = re.sub(r'\bIV\b', '4', text)
    text = re.sub(r'\bIII\b', '3', text)
    text = re.sub(r'\bII\b', '2', text)
    text = re.sub(r'\bI\b', '1', text)
    # Gaengige Abkuerzungen normalisieren
    text = re.sub(r'\bTrp\.?\b', 'Trompete', text, flags=re.IGNORECASE)
    text = re.sub(r'\bPos\.?\b', 'Posaune', text, flags=re.IGNORECASE)
    text = re.sub(r'\bKlar\.?\b', 'Klarinette', text, flags=re.IGNORECASE)
    text = re.sub(r'\bFl\.?\b', 'Floete', text, flags=re.IGNORECASE)
    text = re.sub(r'\bHrn\.?\b', 'Horn', text, flags=re.IGNORECASE)
    text = re.sub(r'\bTen\.?\b', 'Tenorhorn', text, flags=re.IGNORECASE)
    text = re.sub(r'\bFluegel\b', 'Fluegelhorn', text, flags=re.IGNORECASE)
    text = re.sub(r'\bEuph\.?\b', 'Bariton', text, flags=re.IGNORECASE)
    text = re.sub(r'\bPicc?\.?\b', 'Pikolo', text, flags=re.IGNORECASE)
    return text.strip()


def analyze_page_ocr(image_path):
    """Tesseract extrahiert allen Text, llava:7b klassifiziert das Instrument"""
    try:
        img = Image.open(image_path)

        # Ganzes Bild, Kontrast erhoehen fuer kleine Schrift
        enhanced = ImageEnhance.Contrast(img.convert('L')).enhance(2.0)
        text = pytesseract.image_to_string(enhanced, lang='deu+eng', config='--psm 6').strip()
        if not text:
            text = pytesseract.image_to_string(enhanced, lang='deu+eng').strip()
        if not text:
            return 'UNKNOWN', 0.0

        # Normalisieren bevor ans LLM
        text_normalized = normalize_ocr_text(text)
        print(f"OCR normalisiert: '{text_normalized[:300]}'")

        instrument_list = [
            "Klarinette_Es","Klarinette_1","Klarinette_2","Klarinette_3",
            "Floete_1","Floete_2","Floete_Pikolo","Fagott_1",
            "Fluegelhorn_1","Fluegelhorn_2","Fluegelhorn_3",
            "Trompete_1","Trompete_2","Trompete_3",
            "Horn_1","Horn_2","Horn_3","Horn_4",
            "Posaune_1","Posaune_2","Posaune_3",
            "Bass_1","Bass_2",
            "Tenorhorn_1","Tenorhorn_2","Tenorhorn_3","Tenorhorn_Bariton",
            "Schlagwerk_Grosse_Trommel","Schlagwerk_Kleine_Trommel","Schlagwerk_Becken"
        ]

        prompt = """Du analysierst eine Seite aus einem Blasmusik-Notenblatt.
Hier ist der extrahierte und normalisierte Text:

\"\"\"{}\"\"\"

Welches Instrument und welche Stimme? Zahlen = Stimmnummer (Horn 1 = Horn_1, Horn 4 = Horn_4).
Klarinette_Es NUR wenn explizit "Klarinette Es" oder "Klarinette in Es" steht.

Antworte mit NUR EINEM dieser Werte:
{}, UNKNOWN""".format(text_normalized, ', '.join(instrument_list))

        import urllib.request, json as jsonlib
        req = urllib.request.Request(
            'http://localhost:11434/api/generate',
            data=jsonlib.dumps({
                'model': 'llava:7b',
                'prompt': prompt,
                'stream': False,
                'options': {'temperature': 0.0, 'num_predict': 20}
            }).encode(),
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = jsonlib.loads(resp.read())
        answer = result.get('response', '').strip().split()[0].rstrip('.,;:')
        print(f"LLM Antwort: '{answer}'")

        if answer in instrument_list:
            return answer, 0.9
        for instr in instrument_list:
            if instr.lower() == answer.lower():
                return instr, 0.9
        return 'UNKNOWN', 0.0

    except Exception as e:
        print(f"Fehler: {e}")
        return 'UNKNOWN', 0.0

@app.route("/api/ki/analyze", methods=["POST"])
def ki_analyze():
    file = request.files.get("file")
    buch = sanitize_name(request.form.get("buch", ""))
    marsch = sanitize_name(request.form.get("marsch", ""))
    if not file or not buch or not marsch:
        return jsonify({"status": "error", "message": "Fehlende Parameter"})
    session_id = str(uuid.uuid4())
    session_dir = os.path.join(TEMP, session_id)
    os.makedirs(session_dir, exist_ok=True)
    pages = []
    try:
        if file.filename.lower().endswith(".pdf"):
            from pdf2image import convert_from_bytes
            for i, img in enumerate(convert_from_bytes(file.read(), dpi=200)):
                p = os.path.join(session_dir, f"seite_{i+1:02d}.png")
                img.save(p, "PNG"); pages.append(f"seite_{i+1:02d}.png")
        else:
            p = os.path.join(session_dir, "seite_01.png")
            Image.open(file).save(p, "PNG"); pages.append("seite_01.png")
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    results = []
    for page in pages:
        instr, conf = analyze_page_ocr(os.path.join(session_dir, page))
        results.append({"page": page, "instrument": instr, "confidence": conf,
                        "preview_url": f"/api/editor/preview/{session_id}/{page}"})
    return jsonify({"status": "ok", "session_id": session_id,
                   "buch": buch, "marsch": marsch, "pages": results})


@app.route("/api/ki/save", methods=["POST"])
def ki_save():
    """KI-erkannte Seiten speichern (nach manueller Korrektur)"""
    data = request.json
    session_id = data.get("session_id", "")
    buch = data.get("buch", "")
    marsch = data.get("marsch", "")
    pages = data.get("pages", [])  # [{page, instrument}, ...]
    
    # Zaehler pro Instrument fuer Seitennummern
    seite_counter = {}
    saved = 0
    errors = []
    
    conn = get_db()
    try:
        conn.execute("INSERT OR IGNORE INTO marschbuecher (name) VALUES (?)", (buch,))
        conn.commit()
        buch_row = conn.execute("SELECT id FROM marschbuecher WHERE name=?", (buch,)).fetchone()
        conn.execute("INSERT OR IGNORE INTO maersche (buch_id, name) VALUES (?,?)", (buch_row["id"], marsch))
        conn.commit()
        marsch_row = conn.execute("SELECT id FROM maersche WHERE buch_id=? AND name=?", (buch_row["id"], marsch)).fetchone()
        
        for p in pages:
            page = p.get("page", "")
            instr = p.get("instrument", "")
            if not instr or instr == "UNKNOWN" or not page:
                continue
            
            src = os.path.join(TEMP, session_id, page)
            if not os.path.exists(src):
                errors.append(f"{page}: Datei nicht gefunden")
                continue
            
            seite_counter[instr] = seite_counter.get(instr, 0) + 1
            seite = seite_counter[instr]
            
            dest_dir = os.path.join(BASE, instr, buch, marsch)
            os.makedirs(dest_dir, exist_ok=True)
            dest_file = f"seite_{seite:02d}.png"
            dest_path = os.path.join(dest_dir, dest_file)
            shutil.copy2(src, dest_path)
            
            h = file_hash(dest_path)
            conn.execute("""
                INSERT OR REPLACE INTO stimmen (marsch_id, instrument, datei_name, datei_pfad, seite, hash)
                VALUES (?,?,?,?,?,?)
            """, (marsch_row["id"], instr, dest_file, dest_path, seite, h))
            saved += 1
        
        conn.commit()
        
        # Temp-Dateien loeschen
        shutil.rmtree(os.path.join(TEMP, session_id), ignore_errors=True)
        
        return jsonify({"status": "ok", "saved": saved, "errors": errors})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        conn.close()


def _get_local_ips():
    try:
        ips = socket.gethostbyname_ex(socket.gethostname())[2]
        return [ip for ip in ips if not ip.startswith("127.")]
    except Exception:
        return []

def _udp_broadcast():
    msg = b"TUTTI:5000"
    while True:
        for ip in _get_local_ips():
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.bind((ip, 0))
                sock.sendto(msg, ("255.255.255.255", 5001))
                sock.close()
            except Exception:
                pass
        time.sleep(2)


if __name__ == "__main__":
    init_db()
    threading.Thread(target=_udp_broadcast, daemon=True).start()
    print("Tutti-Server laeuft auf http://0.0.0.0:5000")
    print("Web-Interface: http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)