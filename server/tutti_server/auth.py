"""Web-Login: Zugangsdaten in data/auth.json, Session-Signatur, Drosselung."""

from __future__ import annotations

import hmac
import json
import os
import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from flask.sessions import SecureCookieSessionInterface
from werkzeug.security import check_password_hash, generate_password_hash

from .config import Settings

MIN_PASSWORD_LEN = 8


@dataclass(frozen=True)
class Credentials:
    username: str
    password_hash: str
    secret: str

    def check(self, username: str, password: str) -> bool:
        user_ok = hmac.compare_digest(username.encode(), self.username.encode())
        pw_ok = check_password_hash(self.password_hash, password)
        return user_ok and pw_ok


def set_password(settings: Settings, username: str, password: str) -> None:
    username = (username or "").strip()
    if not username:
        raise ValueError("Benutzername darf nicht leer sein")
    if len(password or "") < MIN_PASSWORD_LEN:
        raise ValueError(f"Passwort muss mindestens {MIN_PASSWORD_LEN} Zeichen haben")
    data = {
        "username": username,
        "password_hash": generate_password_hash(password),
        "secret": secrets.token_hex(32),  # neues Secret → alle bestehenden Sessions ungültig
    }
    path = settings.auth_file
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)


class CredentialStore:
    """Liest auth.json und lädt sie neu, sobald sich die Datei ändert."""

    def __init__(self, path: Path):
        self.path = path
        self._stamp: tuple[int, int] | None = None
        self._creds: Credentials | None = None
        self._lock = threading.Lock()

    def get(self) -> Credentials | None:
        try:
            st = self.path.stat()
        except FileNotFoundError:
            return None
        stamp = (st.st_mtime_ns, st.st_size)
        with self._lock:
            if stamp != self._stamp:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                self._creds = Credentials(raw["username"], raw["password_hash"], raw["secret"])
                self._stamp = stamp
            return self._creds


class AuthSessionInterface(SecureCookieSessionInterface):
    """Signiert Session-Cookies mit dem Secret aus auth.json."""

    def __init__(self, store: CredentialStore):
        self.store = store

    def get_signing_serializer(self, app):
        creds = self.store.get()
        if creds is None:
            return None
        from itsdangerous import URLSafeTimedSerializer

        return URLSafeTimedSerializer(
            creds.secret,
            salt=self.salt,
            serializer=self.serializer,
            signer_kwargs={"key_derivation": self.key_derivation, "digest_method": self.digest_method},
        )


class LoginThrottle:
    """Höchstens max_attempts Fehlversuche je Client in window_s Sekunden."""

    def __init__(self, max_attempts: int = 5, window_s: float = 300):
        self.max_attempts = max_attempts
        self.window_s = window_s
        self._fails: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> deque[float]:
        q = self._fails.setdefault(key, deque())
        while q and q[0] <= now - self.window_s:
            q.popleft()
        if not q:
            self._fails.pop(key, None)
        return q

    def retry_after(self, key: str, now: float | None = None) -> int:
        now = time.monotonic() if now is None else now
        with self._lock:
            q = self._prune(key, now)
            if len(q) < self.max_attempts:
                return 0
            return max(1, int(q[0] + self.window_s - now + 0.999))

    def fail(self, key: str, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        with self._lock:
            self._prune(key, now)
            self._fails.setdefault(key, deque()).append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._fails.pop(key, None)
