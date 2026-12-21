"""Logik hinter dem Server-Fenster, ohne Tk (getestet)."""

from __future__ import annotations

import ipaddress

from .auth import MIN_PASSWORD_LEN


def _rank(addr: str) -> int:
    ip = ipaddress.ip_address(addr)
    if ip in ipaddress.ip_network("192.168.0.0/16"):
        return 0  # Heim-WLAN
    if ip in ipaddress.ip_network("10.0.0.0/8"):
        return 1
    if ip in ipaddress.ip_network("172.16.0.0/12"):
        return 2  # oft virtuelle Adapter (Hyper-V, WSL)
    return 3


def web_urls(ifaces: list[tuple[str, str]], port: int) -> list[str]:
    """Adressen der Weboberfläche, Heimnetz zuerst; ohne Netz localhost."""
    addrs = []
    for addr, _ in ifaces:
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        if ip.is_loopback or ip.is_link_local or addr in addrs:
            continue
        addrs.append(addr)
    addrs.sort(key=_rank)
    return [f"http://{a}:{port}" for a in addrs] or [f"http://localhost:{port}"]


def password_problem(user: str, pw: str, pw2: str) -> str | None:
    if not user.strip():
        return "Benutzername fehlt"
    if len(pw) < MIN_PASSWORD_LEN:
        return f"Passwort: mindestens {MIN_PASSWORD_LEN} Zeichen"
    if pw != pw2:
        return "Passwörter stimmen nicht überein"
    return None
