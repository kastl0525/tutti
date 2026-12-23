#!/usr/bin/env python3
"""Tablet-App gegen den echten Tutti-Server: startet ihn mit leeren Daten und führt den Befehl aus.

    python tools/e2e_tablet.py gradle -p android testDebugUnitTest --tests "*RealServerTest*"

Der Test (RealServerTest.kt) bedient die Weboberfläche über die API. Er schaltet den Server über eine Datei
aus und ein (`<ordner>/server`: „aus“ oder „an“) und liest den Zustand aus `<ordner>/zustand`.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))

from tutti_server import resources  # noqa: E402
from tutti_server.api import device  # noqa: E402
from tutti_server.auth import set_password  # noqa: E402
from tutti_server.config import ensure_dirs, load_settings  # noqa: E402
from tutti_server.runner import ServerRunner  # noqa: E402


def main(command: list[str]) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        settings = load_settings(work / "tutti")
        ensure_dirs(settings)
        set_password(settings, "kapellmeister", "geheim123")
        # Update anbieten: neuere Version samt „APK“ (der Inhalt ist für den Test egal)
        apk = work / "tutti.apk"
        apk.write_bytes(bytes(range(256)) * 2000)
        device.get_version = lambda: "99.0.0"
        resources.bundled_apk = lambda: apk

        runner = ServerRunner(settings, backups=False)
        runner.start()
        if runner.error:
            print(runner.error, file=sys.stderr)
            return 1
        switch, state = work / "server", work / "zustand"
        state.write_text("an")
        done = threading.Event()

        def control() -> None:
            while not done.is_set():
                wanted = switch.read_text() if switch.exists() else "an"
                if wanted == "aus" and runner.running:
                    runner.stop()
                    state.write_text("aus")
                elif wanted == "an" and not runner.running:
                    runner.start()
                    state.write_text("an")
                time.sleep(0.05)

        thread = threading.Thread(target=control)
        thread.start()
        try:
            return subprocess.run([*command, f"-PtuttiE2e={work}"], env=os.environ, check=False).returncode
        finally:
            done.set()
            thread.join()
            runner.stop()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
