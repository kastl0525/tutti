#!/usr/bin/env python3
"""Der Notfall mit der fertigen exe: Backup machen, in einem leeren Ordner wiederherstellen, weiterarbeiten.

    python tools/e2e_exe.py server/dist/tutti-server.exe

Läuft in der CI nach dem Bauen. Port 5000 muss frei sein.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "server"), str(ROOT / "tools")]

import gen_testdata
from tutti_server.auth import set_password
from tutti_server.config import load_settings

PASSWORD = "geheim123"


class Client:
    def __init__(self, token: str | None = None):
        self.headers = {"Authorization": f"Bearer {token}"} if token else {}

    def call(self, method: str, path: str, body: dict | bytes | None = None, kind: str = "application/json"):
        data = json.dumps(body).encode() if isinstance(body, dict) else body
        conn = http.client.HTTPConnection("127.0.0.1", 5000, timeout=60)
        try:
            conn.request(method, path, data, {**self.headers, **({"Content-Type": kind} if data else {})})
            r = conn.getresponse()
            raw = r.read()
            if r.status >= 300:
                raise AssertionError(f"{method} {path}: {r.status} {raw[:300]!r}")
            if r.getheader("Set-Cookie"):
                self.headers["Cookie"] = r.getheader("Set-Cookie").split(";")[0]
            return json.loads(raw) if "json" in (r.getheader("Content-Type") or "") else raw
        finally:
            conn.close()


class Pc:
    """Ein Ordner mit nichts als der exe darin, wie beim Kapellmeister."""

    def __init__(self, folder: Path, exe: Path):
        folder.mkdir()
        self.folder = folder
        self.exe = folder / exe.name
        shutil.copy2(exe, self.exe)
        self.env = {k: v for k, v in os.environ.items() if k != "TUTTI_HOME"}
        self.process: subprocess.Popen | None = None

    def run(self, *args: str) -> int:
        return subprocess.run([str(self.exe), *args], cwd=self.folder, env=self.env, timeout=120, check=False).returncode

    def start(self) -> Client:
        """Doppelklick: mit Fenster. Das Passwort steht schon, sonst würde das Fenster danach fragen."""
        set_password(load_settings(self.folder), "kapellmeister", PASSWORD)
        self.process = subprocess.Popen([str(self.exe)], cwd=self.folder, env=self.env)
        end = time.monotonic() + 60
        while True:
            try:
                Client().call("GET", "/api/version")
                break
            except (OSError, http.client.HTTPException):
                if time.monotonic() > end or self.process.poll() is not None:
                    raise AssertionError("Server startet nicht") from None
                time.sleep(0.3)
        web = Client()
        web.call("POST", "/api/auth/login", {"username": "kapellmeister", "password": PASSWORD})
        return web

    def power_off(self) -> None:
        """Wie Stecker ziehen: nichts wird sauber beendet."""
        if self.process is None:
            return
        if sys.platform == "win32":  # die exe startet sich selbst ein zweites Mal
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.process.pid)], capture_output=True, check=False)
        else:
            self.process.kill()
        self.process.wait(30)
        self.process = None
        time.sleep(1)


def content(web: Client) -> dict:
    """Alles, was der Kapellmeister wieder braucht."""
    books = web.call("GET", "/api/books")
    return {
        "books": books,
        "marches": [web.call("GET", f"/api/books/{b['id']}/marches") for b in books],
        "musicians": [(m["name"], m["instruments"]) for m in web.call("GET", "/api/musicians")],
        "instruments": web.call("GET", "/api/instruments"),
        "lineups": web.call("GET", "/api/lineups"),
    }


def step(text: str) -> None:
    print(f"- {text}", flush=True)


def same(what: str, expected, actual) -> None:
    if expected != actual:
        raise AssertionError(f"{what} stimmt nicht:\n  erwartet {str(expected)[:600]}\n  ist      {str(actual)[:600]}")


def main(exe: Path) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows-Konsole
    pcs: list[Pc] = []
    # Leerzeichen und Umlaut im Pfad, wie „C:\\Users\\Jörg\\Tutti Noten“
    with tempfile.TemporaryDirectory(prefix="Tutti Jörg ", ignore_cleanup_errors=True) as tmp:
        work = Path(tmp)
        try:
            gen_testdata.main(str(work / "testdaten"))

            step("Neuer Ordner: Testdaten einspielen und starten")
            old = Pc(work / "alter PC", exe)
            pcs.append(old)
            same("Rückgabe von restore", 0, old.run("restore", str(work / "testdaten" / "tutti-testdaten.zip")))
            web = old.start()
            same("Bücher", 4, len(web.call("GET", "/api/books")))

            step("Gerät anmelden und zuordnen, eine Seite ersetzen")
            token = Client().call("POST", "/api/device/register", {"serial": "e2e-tablet", "model": "E2E", "platform": "android"})["token"]
            musician = next(m for m in web.call("GET", "/api/musicians") if m["name"] == "Test A")
            device = web.call("GET", "/api/devices")[0]
            web.call("PATCH", f"/api/devices/{device['id']}", {"musician_id": musician["id"]})
            book = next(b for b in web.call("GET", "/api/books") if b["name"] == "Marschbuch Test")
            march = web.call("GET", f"/api/books/{book['id']}/marches")[0]
            png = (work / "testdaten" / "Marsch neu.png").read_bytes()
            upload = b'--g\r\nContent-Disposition: form-data; name="file"; filename="n.png"\r\n\r\n' + png + b"\r\n--g--\r\n"
            sid = web.call("POST", "/api/editor/sessions", upload, "multipart/form-data; boundary=g")["session_id"]
            web.call("POST", f"/api/editor/sessions/{sid}/pages/0/save", {"march_id": march["id"], "instrument": "Horn_1", "number": 1})

            step("Restore bei laufendem Server ändert nichts")
            same("Rückgabe von restore", 1, old.run("restore", str(work / "testdaten" / "tutti-testdaten.zip")))
            before = content(web)
            manifest = Client(token).call("GET", "/api/device/manifest/Horn_1")

            step("Backup machen, PC fällt aus")
            web.call("POST", "/api/backup/run")
            old.power_off()
            backup = max((old.folder / "backups").glob("tutti-*.zip"), key=lambda p: (p.stat().st_mtime, p.name))

            step("Neuer PC: nur exe und Backup")
            new = Pc(work / "neuer PC", exe)
            pcs.append(new)
            shutil.copy2(backup, new.folder / backup.name)
            same("Rückgabe von restore", 0, new.run("restore", backup.name))
            web = new.start()
            same("Inhalt", before, content(web))
            tablet = Client(token)
            after = tablet.call("GET", "/api/device/manifest/Horn_1")
            same("Noten für das Gerät", manifest["books"], after["books"])
            pages = [p for b in after["books"] for m in b["marches"] for p in m["pages"]]
            for p in pages:
                same(f"Seite {p['id']}", p["hash"], hashlib.sha256(tablet.call("GET", f"/api/device/pages/{p['id']}")).hexdigest())
            step(f"{len(pages)} Seiten unverändert, das Gerät ist noch angemeldet")
            new.power_off()

            step("Falsches Backup auf dem neuen PC: Daten bleiben")
            (new.folder / "kaputt.zip").write_bytes(backup.read_bytes()[:5000])
            same("Rückgabe von restore", 1, new.run("restore", "kaputt.zip"))
            same("Inhalt", before, content(new.start()))
        finally:
            for pc in pcs:
                pc.power_off()
    print("Notfall mit der exe: alles in Ordnung")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(Path(sys.argv[1]).resolve()))
