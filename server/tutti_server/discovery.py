"""UDP-Server-Erkennung, Protokoll v2 (siehe docs/discovery.md).

Anfrage (Gerät → UDP 5001 und 47801, Broadcast):   TUTTI?2
Antwort (Unicast an Absender) und Ankündigung (Broadcast je Interface → UDP 5002):
                                          TUTTI!2 <http_port> <name>
"""

from __future__ import annotations

import logging
import re
import socket
import threading

log = logging.getLogger("tutti.discovery")

QUERY = b"TUTTI?2"
REPLY_PREFIX = b"TUTTI!2"
MAX_NAME = 32


def parse_query(data: bytes) -> bool:
    return data.rstrip(b"\r\n") == QUERY and len(data) <= len(QUERY) + 2


def build_reply(http_port: int, name: str) -> bytes:
    clean = re.sub(r"[^\x21-\x7e]", "_", name or "")[:MAX_NAME] or "Tutti"
    return b"%s %d %s" % (REPLY_PREFIX, http_port, clean.encode("ascii"))


def ipv4_interfaces() -> list[tuple[str, str]]:
    """(Adresse, Broadcast) je aktivem IPv4-Interface, ohne Loopback."""
    import ipaddress

    import psutil

    stats = psutil.net_if_stats()
    out = []
    for name, addrs in psutil.net_if_addrs().items():
        if name in stats and not stats[name].isup:
            continue
        for a in addrs:
            if a.family != socket.AF_INET or a.address.startswith("127."):
                continue
            bcast = a.broadcast
            if not bcast and a.netmask:
                bcast = str(ipaddress.IPv4Network(f"{a.address}/{a.netmask}", strict=False).broadcast_address)
            out.append((a.address, bcast or "255.255.255.255"))
    return out


class _Worker:
    def __init__(self):
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name=type(self).__name__, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=5)

    def _run(self) -> None:  # pragma: no cover - überschrieben
        raise NotImplementedError


class QueryResponder(_Worker):
    def __init__(self, settings, port: int | None = None):
        super().__init__()
        self.settings = settings
        self.port = settings.discovery_port if port is None else port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):  # Windows: kein anderer Prozess darf mitlauschen
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("0.0.0.0", self.port))
        self.sock.settimeout(0.5)

    def _run(self) -> None:
        reply = build_reply(self.settings.http_port, self.settings.server_name)
        while not self._stop.is_set():
            try:
                data, addr = self.sock.recvfrom(512)
            except TimeoutError:
                continue
            except OSError as e:
                log.debug("discovery recv: %s", e)  # z. B. Windows ICMP-Port-Unreachable
                continue
            if parse_query(data):
                try:
                    self.sock.sendto(reply, addr)
                except OSError as e:
                    log.warning("Antwort an %s fehlgeschlagen: %s", addr, e)
        self.sock.close()


def open_responders(settings) -> tuple[list[QueryResponder], list[tuple[int, OSError]]]:
    """Öffnet einen Responder je Anfrage-Port (5001 und 47801).

    Ein belegter Port (z. B. 5001 durch ein anderes Programm) wird übersprungen;
    Rückgabe: (geöffnete Responder, [(Port, Fehler)] der übersprungenen)."""
    responders: list[QueryResponder] = []
    failed: list[tuple[int, OSError]] = []
    for port in dict.fromkeys((settings.discovery_port, settings.discovery_port_alt)):
        try:
            responders.append(QueryResponder(settings, port))
        except OSError as e:
            failed.append((port, e))
    return responders, failed


class Announcer(_Worker):
    def __init__(self, settings, interval_s: float = 3):
        super().__init__()
        self.settings = settings
        self.interval_s = interval_s

    def announce_once(self) -> int:
        """Sendet auf jedem Interface einzeln an dessen Broadcast-Adresse; gibt Anzahl Erfolge zurück."""
        msg = build_reply(self.settings.http_port, self.settings.server_name)
        ok = 0
        for addr, bcast in ipv4_interfaces():
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                s.bind((addr, 0))
                s.sendto(msg, (bcast, self.settings.announce_port))
                ok += 1
            except OSError as e:
                log.debug("Ankündigung über %s fehlgeschlagen: %s", addr, e)
            finally:
                s.close()
        return ok

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.announce_once()
            except Exception:  # noqa: BLE001 - Thread darf nie sterben
                log.exception("Ankündigung fehlgeschlagen")
            self._stop.wait(self.interval_s)
