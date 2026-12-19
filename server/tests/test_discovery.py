import dataclasses
import socket

import pytest

from tutti_server import discovery
from tutti_server.discovery import Announcer, QueryResponder, build_reply, parse_query


def free_udp_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_responder_answers(settings):
    port = free_udp_port()
    responder = QueryResponder(dataclasses.replace(settings, discovery_port=port))
    responder.start()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(2)
        s.sendto(b"TUTTI?2", ("127.0.0.1", port))
        data, _ = s.recvfrom(256)
        assert data == b"TUTTI!2 5000 Tutti"
        s.sendto(b"TUTTI?1", ("127.0.0.1", port))  # Müll bleibt unbeantwortet
        s.settimeout(0.3)
        with pytest.raises(TimeoutError):
            s.recvfrom(256)
        s.close()
    finally:
        responder.stop()


@pytest.mark.parametrize("junk", [b"", b"TUTTI?1", b"TUTTI?2x", b"TUTTIFIND", b"A" * 512, b"TUTTI?2\x00"])
def test_query_rejects_garbage(junk):
    assert parse_query(junk) is False


def test_query_accepts_trailing_newline():
    assert parse_query(b"TUTTI?2") and parse_query(b"TUTTI?2\n") and parse_query(b"TUTTI?2\r\n")


def test_reply_sanitizes_name():
    assert build_reply(5000, "Musikkapelle Seeham") == b"TUTTI!2 5000 Musikkapelle_Seeham"
    assert build_reply(8080, "Grüß\tdi") == b"TUTTI!2 8080 Gr___di"
    assert build_reply(5000, "x" * 40) == b"TUTTI!2 5000 " + b"x" * 32
    assert build_reply(5000, "") == b"TUTTI!2 5000 Tutti"


def test_interfaces_skip_loopback():
    for addr, bcast in discovery.ipv4_interfaces():
        assert not addr.startswith("127.") and bcast


def test_announcer_sends_once_per_interface(monkeypatch, settings):
    ifaces = [("192.168.1.10", "192.168.1.255"), ("172.20.0.5", "172.20.255.255"), ("10.0.0.2", "10.0.0.255")]
    monkeypatch.setattr(discovery, "ipv4_interfaces", lambda: ifaces)
    sent = []

    class FakeSock:
        def __init__(self, *a):
            self.bound = None

        def setsockopt(self, *a):
            pass

        def bind(self, addr):
            self.bound = addr

        def sendto(self, data, addr):
            sent.append((self.bound[0], data, addr))

        def close(self):
            pass

    monkeypatch.setattr(discovery.socket, "socket", FakeSock)
    Announcer(settings).announce_once()
    assert sent == [(a, b"TUTTI!2 5000 Tutti", (b, 5002)) for a, b in ifaces]


def test_announcer_survives_failing_interface(monkeypatch, settings):
    ifaces = [("1.1.1.1", "1.1.1.255"), ("2.2.2.2", "2.2.2.255")]
    monkeypatch.setattr(discovery, "ipv4_interfaces", lambda: ifaces)
    sent = []

    class FakeSock:
        def __init__(self, *a):
            pass

        def setsockopt(self, *a):
            pass

        def bind(self, addr):
            if addr[0] == "1.1.1.1":
                raise OSError("down")

        def sendto(self, data, addr):
            sent.append(addr)

        def close(self):
            pass

    monkeypatch.setattr(discovery.socket, "socket", FakeSock)
    assert Announcer(settings).announce_once() == 1
    assert sent == [("2.2.2.255", 5002)]


def test_announcer_start_stop(settings, monkeypatch):
    monkeypatch.setattr(discovery, "ipv4_interfaces", lambda: [])
    a = Announcer(settings, interval_s=0.05)
    a.start()
    a.stop()
    assert not a._thread.is_alive()


def test_responder_uses_exclusive_bind_on_windows(settings, monkeypatch):
    opts = []

    class FakeSock:
        def __init__(self, *a):
            pass

        def setsockopt(self, level, opt, val):
            opts.append(opt)

        def bind(self, addr):
            pass

        def settimeout(self, t):
            pass

    monkeypatch.setattr(discovery.socket, "socket", FakeSock)
    monkeypatch.setattr(discovery.socket, "SO_EXCLUSIVEADDRUSE", -5, raising=False)
    QueryResponder(settings)
    assert opts == [-5]


def test_settings_have_second_query_port(settings):
    assert settings.discovery_port_alt == 47801


def test_open_responders_skips_busy_port_and_answers_on_the_other(settings):
    busy = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    busy.bind(("0.0.0.0", 0))  # wie tagsrv.exe auf 5001
    busy_port = busy.getsockname()[1]
    alt = free_udp_port()
    cfg = dataclasses.replace(settings, discovery_port=busy_port, discovery_port_alt=alt)
    responders, failed = discovery.open_responders(cfg)
    try:
        assert [r.port for r in responders] == [alt]
        assert [p for p, _ in failed] == [busy_port]
        for r in responders:
            r.start()
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(2)
        s.sendto(b"TUTTI?2", ("127.0.0.1", alt))
        assert s.recvfrom(256)[0] == b"TUTTI!2 5000 Tutti"
        s.close()
    finally:
        for r in responders:
            r.stop()
        busy.close()


def test_open_responders_reports_failures(settings, monkeypatch):
    def boom(self, cfg, port):
        raise OSError(10048, "belegt")

    monkeypatch.setattr(discovery.QueryResponder, "__init__", boom)
    responders, failed = discovery.open_responders(settings)
    assert responders == []
    assert [p for p, _ in failed] == [5001, 47801]
