"""Das Server-Fenster selbst, mit echtem Tk (CI: Linux unter xvfb und Windows); das Symbol ist nachgebaut."""

import os
import sys
import time
import types

import pytest

import tutti_server.discovery as discovery
import tutti_server.window as window
from tutti_server.auth import set_password
from tutti_server.config import ensure_dirs, load_settings

tkinter = pytest.importorskip("tkinter")


class FakeRunner:
    def __init__(self):
        self.error = None
        self.notice = None
        self.starts = 0

    def start(self):
        self.starts += 1

    def stop(self):
        pass


class FakeAutostart:
    supported = True
    enabled = False

    def enable(self):
        raise OSError("Zugriff verweigert")

    def disable(self):
        pass


class FakeTray:
    def __init__(self, *_):
        pass

    def run_detached(self):
        pass

    def notify(self, *_):
        pass

    def stop(self):
        pass


_RealTk = tkinter.Tk


def _open_tk():
    """Windows in der CI: Tk-Dateien sind manchmal kurz nicht lesbar, wenn viele Fenster folgen."""
    for _ in range(20 if sys.platform == "win32" else 1):
        try:
            return _RealTk()
        except tkinter.TclError as e:
            error = e
            time.sleep(0.25)
    raise error


@pytest.fixture
def make(tmp_path, monkeypatch):
    try:
        _open_tk().destroy()
    except tkinter.TclError as e:
        if os.environ.get("CI"):
            raise  # dort darf nichts still ausfallen
        pytest.skip(f"kein Bildschirm: {e}")
    tray = types.SimpleNamespace(Icon=FakeTray, Menu=lambda *a: a, MenuItem=lambda *a, **k: a)
    monkeypatch.setitem(sys.modules, "pystray", tray)
    monkeypatch.setattr(discovery, "ipv4_interfaces", lambda: [("192.168.1.20", "")])
    failed, windows = [], []
    monkeypatch.setattr(tkinter.Tk, "report_callback_exception", lambda self, *a: failed.append(a[1]))
    monkeypatch.setattr(tkinter, "Tk", _open_tk)
    settings = load_settings(tmp_path)
    ensure_dirs(settings)

    def build(password=True, **kw):
        if password:
            set_password(settings, "kapellmeister", "geheim123")
        w = window.ServerWindow(settings, FakeRunner(), FakeAutostart(), tmp_path / "tutti.log", **kw)
        windows.append(w)
        w.root.update()
        return w

    yield build
    for w in windows:
        w.root.destroy()
    assert failed == []


def _all(widget):
    yield widget
    for c in widget.winfo_children():
        yield from _all(c)


def widgets(w, kind):
    return [c for c in _all(w.body) if c.winfo_class() == kind]


def text(w):
    kinds = ("Label", "Button", "Checkbutton")
    return "\n".join(str(c.cget("text")) for k in kinds for c in widgets(w, k))


def click(w, label):
    next(b for b in widgets(w, "Button") if b.cget("text") == label).invoke()
    w.root.update()


def test_first_start_asks_for_password_even_when_hidden(make):
    w = make(password=False, start_hidden=True)
    assert w.root.state() == "normal"
    _, pw, pw2 = widgets(w, "Entry")
    pw.insert(0, "geheim123")
    click(w, "Speichern")
    assert "stimmen nicht überein" in text(w)
    pw2.insert(0, "geheim123")
    click(w, "Speichern")
    assert "Läuft" in text(w)
    assert not w.root.bind("<Return>")  # Eingabetaste gehört nur zum Passwortfeld


def test_shows_new_address_when_network_comes_later(make, monkeypatch):
    monkeypatch.setattr(discovery, "ipv4_interfaces", lambda: [])
    w = make()
    assert "http://localhost:5000" in text(w)
    monkeypatch.setattr(discovery, "ipv4_interfaces", lambda: [("192.168.1.20", "")])
    w.refresh()
    assert "http://192.168.1.20:5000" in text(w) and "localhost" not in text(w)


def test_opening_the_window_shows_the_current_state(make):
    w = make()
    w.hide()
    w.runner.error = "Server wurde unerwartet beendet."
    w.show()
    assert "Gestoppt" in text(w) and "unerwartet beendet" in text(w)


def test_refresh_leaves_unchanged_view_and_password_alone(make):
    w = make()
    before = widgets(w, "Button")
    w.refresh()
    assert widgets(w, "Button") == before
    w.show_password()
    w.runner.error = "Fehler"
    w.refresh()
    assert widgets(w, "Entry")


def test_refreshes_by_itself(make, monkeypatch):
    monkeypatch.setattr(window, "REFRESH_MS", 20)
    w = make()
    w.runner.error = "Server wurde unerwartet beendet."
    w.root.after(400, w.root.quit)
    w.root.mainloop()
    assert "Gestoppt" in text(w)


def test_autostart_failure_is_explained(make):
    w = make()
    widgets(w, "Checkbutton")[0].invoke()
    w.root.update()
    assert w.auto_var.get() is False
    assert "Autostart nicht geändert" in text(w) and "Zugriff verweigert" in text(w)


def test_start_problem_opens_the_window(make, monkeypatch):
    monkeypatch.setattr(FakeRunner, "__init__", lambda self: vars(self).update(error="DB", notice=None))
    assert make(start_hidden=True).root.state() == "normal"


def test_notice_is_shown_while_running(make):
    w = make()
    w.runner.notice = "tutti.toml ist nicht lesbar."
    w.refresh()
    assert "Läuft" in text(w) and "tutti.toml ist nicht lesbar." in text(w)


def test_damaged_password_file_asks_again(make, tmp_path):
    settings = load_settings(tmp_path)
    settings.auth_file.write_text("", encoding="utf-8")
    w = make(password=False, start_hidden=True)
    assert w.root.state() == "normal"
    assert "Passwort für die Weboberfläche" in text(w)


def test_retry_starts_the_server_again(make, monkeypatch):
    w = make()
    w.runner.error = "Port 5000 ist belegt."
    w.refresh()
    started = {"error": None, "starts": 1}
    monkeypatch.setattr(FakeRunner, "start", lambda self: vars(self).update(started))
    click(w, "Erneut versuchen")
    assert w.runner.starts == 1 and "Läuft" in text(w)


def test_closing_hides_the_window_only_with_a_tray_icon(make, monkeypatch):
    w = make()
    w.hide()
    assert w.root.state() == "withdrawn"
    w.show()
    w.tray, asked = None, []
    monkeypatch.setattr(w, "quit", lambda: asked.append(True))
    w.hide()  # ohne Symbol käme man nicht mehr an Tutti heran
    assert asked == [True] and w.root.state() == "normal"
