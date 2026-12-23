"""Server-Fenster für Windows: Stand, Adresse, Öffnen/Beenden, Passwort beim ersten Start.

Schließen versteckt das Fenster; Tutti läuft als Symbol neben der Uhr weiter (pystray).
Tk ist nicht threadsicher: Aufrufe aus dem Symbol-Menü laufen über eine Warteschlange.
"""

from __future__ import annotations

import logging
import os
import queue
import sys
import webbrowser
from pathlib import Path

from .auth import has_password
from .runner import is_tutti
from .version import get_version
from .window_model import password_problem, web_urls

log = logging.getLogger("tutti")

ASSETS = Path(__file__).resolve().parent / "assets"

# Farben aus dem Design System „Tutti“ (web/src/styles/tokens.css, hell)
BG = "#F2F4EE"
SURFACE = "#FFFFFF"
TEXT = "#1C2618"
MUTED = "#535E4C"
BORDER = "#DDE2D6"
BORDER_STRONG = "#808A77"
ACCENT = "#34502A"
ACCENT_HOVER = "#2A4122"
ACCENT_INK = "#243A1C"
OK = "#2E7D32"
DANGER = "#B42318"
WARN = "#7A4F00"

REFRESH_MS = 3000  # so oft gleicht das offene Fenster Stand und Adresse ab


def _assets_dir() -> Path:
    base = Path(getattr(sys, "_MEIPASS", "")) / "tutti_server" / "assets"
    return base if base.is_dir() else ASSETS


def _register_fonts() -> str:
    """Instrument Sans nur für dieses Programm laden (Windows); sonst Systemschrift."""
    if sys.platform != "win32":
        return "Instrument Sans"
    try:
        import ctypes

        fr_private = 0x10
        ok = 0
        for f in ("InstrumentSans-Regular.ttf", "InstrumentSans-SemiBold.ttf"):
            ok += ctypes.windll.gdi32.AddFontResourceExW(str(_assets_dir() / f), fr_private, 0)
        return "Instrument Sans" if ok else "Segoe UI"
    except Exception:  # noqa: BLE001
        return "Segoe UI"


def _dpi_aware() -> None:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:  # noqa: BLE001
            pass


def _open_path(path: Path) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606 - eigene Datei/Ordner
    else:
        webbrowser.open(path.as_uri())


class ServerWindow:
    def __init__(
        self, settings, runner, autostart, log_file: Path, start_hidden: bool = False, password_only=False
    ):
        import tkinter as tk

        self.tk = tk
        self.settings = settings
        self.runner = runner
        self.autostart = autostart
        self.log_file = log_file
        self.calls: queue.Queue = queue.Queue()
        self.tray = None
        self.told_about_tray = False
        self.password_only = password_only
        self.shown: tuple | None = None  # angezeigter Stand; None: Passwortfeld

        _dpi_aware()
        self.root = tk.Tk()
        family = _register_fonts()
        self.f_body = (family, 11)
        self.f_ui = (family, 10)
        self.f_small = (family, 9)
        self.f_title = (family, 13, "bold")
        self.root.title("Tutti")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self.root.minsize(420, 0)
        try:
            self.icon_img = tk.PhotoImage(file=str(_assets_dir() / "tutti-icon-64.png"))
            self.root.iconphoto(True, self.icon_img)
            self.logo_img = tk.PhotoImage(file=str(_assets_dir() / "tutti-logo.png")).subsample(2, 2)
        except tk.TclError:
            self.icon_img = self.logo_img = None
        self.root.protocol("WM_DELETE_WINDOW", self.hide)

        self.body = tk.Frame(self.root, bg=BG, padx=28, pady=20)
        self.body.pack(fill="both", expand=True)
        if password_only:
            self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)
            self.show_password()
            return
        if has_password(self.settings):
            self.show_status()
            start_hidden = start_hidden and self.runner.error is None
        else:
            self.show_password()
            start_hidden = False
        self._start_tray()
        self.root.after(150, self._poll)
        self.root.after(REFRESH_MS, self._refresh_later)
        if start_hidden:
            self.root.withdraw()

    # ---- Bausteine ----

    def _clear(self):
        self.root.unbind("<Return>")
        for w in self.body.winfo_children():
            w.destroy()
        if self.logo_img is not None:
            self.tk.Label(self.body, image=self.logo_img, bg=BG).pack(anchor="w", pady=(0, 12))

    def _button(self, parent, text, command, primary=False):
        tk = self.tk
        b = tk.Button(
            parent,
            text=text,
            command=command,
            font=self.f_ui + (("bold",) if primary else ()),
            bg=ACCENT if primary else SURFACE,
            fg="#FFFFFF" if primary else TEXT,
            activebackground=ACCENT_HOVER if primary else BORDER,
            activeforeground="#FFFFFF" if primary else TEXT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=ACCENT if primary else BORDER_STRONG,
            padx=16,
            pady=8,
            cursor="hand2",
        )
        return b

    def _link(self, parent, text, command, font=None):
        lbl = self.tk.Label(
            parent, text=text, font=font or self.f_small, fg=ACCENT_INK, bg=BG, cursor="hand2"
        )
        lbl.bind("<Button-1>", lambda _e: command())
        return lbl

    # ---- Ansichten ----

    def _state(self) -> tuple:
        return self.runner.error, self.runner.notice, tuple(self.urls()[:2])

    def refresh(self):
        """Statusansicht neu aufbauen, falls Stand oder Adresse anders sind (z. B. WLAN kam später)."""
        if self.shown is not None and self.shown != self._state():
            self.show_status()

    def _refresh_later(self):
        if self.root.state() != "withdrawn":
            self.refresh()
        self.root.after(REFRESH_MS, self._refresh_later)

    def _message(self, message, color):
        self.tk.Label(
            self.body, text=message, font=self.f_ui, fg=color, bg=BG, wraplength=380, justify="left"
        ).pack(anchor="w", pady=(6, 0))

    def show_status(self):
        tk = self.tk
        self._clear()
        self.shown = self._state()
        error, notice, urls = self.shown
        state = tk.Frame(self.body, bg=BG)
        state.pack(anchor="w", fill="x")
        dot = tk.Canvas(state, width=12, height=12, bg=BG, highlightthickness=0)
        ok = error is None
        dot.create_oval(2, 2, 11, 11, fill=OK if ok else DANGER, outline="")
        dot.pack(side="left", padx=(0, 8))
        tk.Label(state, text="Läuft" if ok else "Gestoppt", font=self.f_title, fg=TEXT, bg=BG).pack(
            side="left"
        )
        if not ok:
            self._message(error, DANGER)
        else:
            for url in urls:
                self._link(self.body, url, lambda u=url: webbrowser.open(u), font=self.f_body).pack(
                    anchor="w", pady=(6, 0)
                )
            if notice:
                self._message(notice, WARN)

        row = tk.Frame(self.body, bg=BG)
        row.pack(anchor="w", pady=(18, 0))
        if ok:
            self._button(row, "Weboberfläche öffnen", self.open_web, primary=True).pack(side="left")
        else:
            self._button(row, "Erneut versuchen", self.retry, primary=True).pack(side="left")
        self._button(row, "Beenden", self.quit).pack(side="left", padx=(8, 0))

        tk.Frame(self.body, bg=BORDER, height=1).pack(fill="x", pady=(20, 12))
        if self.autostart.supported:
            self.auto_var = tk.BooleanVar(value=self.autostart.enabled)
            tk.Checkbutton(
                self.body,
                text="Nach der Windows-Anmeldung starten",
                variable=self.auto_var,
                command=self.toggle_autostart,
                font=self.f_ui,
                fg=TEXT,
                bg=BG,
                activebackground=BG,
                selectcolor=SURFACE,
                cursor="hand2",
            ).pack(anchor="w")
            self.auto_err = tk.Label(
                self.body, font=self.f_small, fg=DANGER, bg=BG, wraplength=380, justify="left"
            )
        self.foot = foot = tk.Frame(self.body, bg=BG)
        foot.pack(fill="x", pady=(8, 0))
        self._link(foot, "Protokoll", lambda: _open_path(self.log_file)).pack(side="left")
        tk.Label(foot, text="·", font=self.f_small, fg=MUTED, bg=BG).pack(side="left", padx=4)
        self._link(foot, "Datenordner", lambda: _open_path(self.settings.data_dir)).pack(side="left")
        tk.Label(foot, text=f"Tutti {get_version()}", font=self.f_small, fg=MUTED, bg=BG).pack(side="right")

    def show_password(self):
        tk = self.tk
        self._clear()
        self.shown = None
        tk.Label(self.body, text="Passwort für die Weboberfläche", font=self.f_title, fg=TEXT, bg=BG).pack(
            anchor="w"
        )
        fields = {}
        for key, label, default, secret in (
            ("user", "Benutzername", "kapellmeister", False),
            ("pw", "Passwort", "", True),
            ("pw2", "Passwort wiederholen", "", True),
        ):
            tk.Label(self.body, text=label, font=self.f_ui, fg=TEXT, bg=BG).pack(anchor="w", pady=(12, 2))
            e = tk.Entry(
                self.body,
                font=self.f_body,
                show="•" if secret else "",
                relief="flat",
                highlightthickness=1,
                highlightbackground=BORDER_STRONG,
                highlightcolor=ACCENT,
                bg=SURFACE,
                fg=TEXT,
                width=32,
            )
            e.insert(0, default)
            e.pack(anchor="w", ipady=6)
            fields[key] = e
        err = tk.Label(self.body, text="", font=self.f_ui, fg=DANGER, bg=BG)
        err.pack(anchor="w", pady=(8, 0))

        def save(_e=None):
            user, pw, pw2 = fields["user"].get().strip(), fields["pw"].get(), fields["pw2"].get()
            problem = password_problem(user, pw, pw2)
            if problem:
                err.configure(text=problem)
                return
            from .auth import set_password

            try:
                set_password(self.settings, user, pw)
            except (OSError, ValueError) as e:
                err.configure(text=str(e))
                return
            log.info("Passwort für %s gesetzt", user)
            if self.password_only:
                from tkinter import messagebox

                messagebox.showinfo(
                    "Tutti", "Passwort gesetzt. Alle Browser sind abgemeldet.", parent=self.root
                )
                self.root.destroy()
                return
            self.show_status()

        self._button(self.body, "Speichern", save, primary=True).pack(anchor="w", pady=(10, 0))
        self.root.bind("<Return>", save)
        fields["pw"].focus_set()

    # ---- Aktionen ----

    def urls(self) -> list[str]:
        try:
            from .discovery import ipv4_interfaces

            return web_urls(ipv4_interfaces(), self.settings.http_port)
        except Exception:  # noqa: BLE001
            return web_urls([], self.settings.http_port)

    def retry(self):
        self.runner.stop()
        self.runner.start()
        self.show_status()

    def open_web(self):
        webbrowser.open(f"http://localhost:{self.settings.http_port}/")

    def toggle_autostart(self):
        try:
            self.autostart.enable() if self.auto_var.get() else self.autostart.disable()
            self.auto_err.pack_forget()
        except (OSError, RuntimeError) as e:
            log.error("Autostart: %s", e)
            self.auto_var.set(self.autostart.enabled)
            self.auto_err.configure(text=f"Autostart nicht geändert: {e}")
            self.auto_err.pack(anchor="w", before=self.foot)

    def show(self):
        self.refresh()
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide(self):
        if self.tray is None:
            self.quit()
            return
        self.root.withdraw()
        if not self.told_about_tray:
            self.told_about_tray = True
            try:
                self.tray.notify("Tutti läuft weiter. Symbol neben der Uhr.", "Tutti")
            except Exception:  # noqa: BLE001
                pass

    def quit(self):
        from tkinter import messagebox

        if self.root.state() == "withdrawn":
            self.show()
        if not messagebox.askokcancel(
            "Tutti beenden", "Geräte können dann nicht synchronisieren.", parent=self.root
        ):
            return
        if self.tray is not None:
            self.tray.stop()
        self.runner.stop()
        self.root.destroy()

    # ---- Symbol neben der Uhr ----

    def _start_tray(self):
        try:
            import pystray
            from PIL import Image
        except Exception as e:  # noqa: BLE001 - ohne Symbol bleibt nur das Fenster
            log.info("Kein Symbol im Infobereich: %s", e)
            return

        def later(fn):
            return lambda *_: self.calls.put(fn)

        menu = pystray.Menu(
            pystray.MenuItem("Fenster öffnen", later(self.show), default=True),
            pystray.MenuItem("Weboberfläche öffnen", later(self.open_web)),
            pystray.MenuItem("Beenden", later(self.quit)),
        )
        image = Image.open(_assets_dir() / "tutti-icon-64.png")
        self.tray = pystray.Icon("tutti", image, f"Tutti {get_version()}", menu)
        self.tray.run_detached()

    def _poll(self):
        try:
            while True:
                self.calls.get_nowait()()
        except queue.Empty:
            pass
        try:
            self.root.after(150, self._poll)
        except self.tk.TclError:
            pass  # Fenster schon geschlossen

    def run(self):
        self.root.mainloop()


def run_window(settings, start_hidden: bool = False) -> int:
    from logging.handlers import RotatingFileHandler

    from .autostart import default_autostart
    from .config import ensure_dirs
    from .runner import ServerRunner

    log_file = settings.home / "logs" / "tutti.log"
    try:
        ensure_dirs(settings)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    except OSError as e:
        _message_box(f"Tutti kann im Ordner {settings.home} nicht schreiben.\n\n{e}")
        return 1
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logging.getLogger().addHandler(handler)
    logging.getLogger().setLevel(logging.INFO)

    from .__main__ import port_free

    if not port_free(settings.http_port) and is_tutti(settings.http_port):
        # läuft schon (z. B. versteckt neben der Uhr): Weboberfläche öffnen statt zweitem Server.
        # Belegt ein anderes Programm den Port, sagt es das Fenster.
        webbrowser.open(f"http://localhost:{settings.http_port}/")
        return 0
    autostart = default_autostart()
    try:
        autostart.refresh()
    except OSError as e:
        log.warning("Autostart nicht erneuert: %s", e)
    runner = ServerRunner(settings)
    runner.start()
    log.info("Tutti %s gestartet, Daten in %s", get_version(), settings.data_dir)
    try:
        window = ServerWindow(settings, runner, autostart, log_file, start_hidden=start_hidden)
    except Exception:  # noqa: BLE001 - Server soll auch ohne Fenster weiterlaufen
        log.exception("Fenster startet nicht")
        _message_box(f"Das Tutti-Fenster startet nicht. Der Server läuft trotzdem.\n\nProtokoll: {log_file}")
        runner.wait()
        runner.stop()
        return 1
    window.run()
    runner.stop()
    return 0


def _message_box(text: str) -> None:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(None, text, "Tutti", 0x40)
        except Exception:  # noqa: BLE001
            pass


def run_password_window(settings) -> int:
    """`set-password` in der Fenster-exe: Passwort im Fenster statt in der Konsole."""
    from .autostart import Autostart
    from .config import ensure_dirs

    ensure_dirs(settings)
    ServerWindow(
        settings, None, Autostart(None, None), settings.home / "logs" / "tutti.log", password_only=True
    ).run()
    return 0
