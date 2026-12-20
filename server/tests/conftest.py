import pytest

from tutti_server.app import create_app
from tutti_server.config import load_settings


@pytest.fixture
def settings(tmp_path):
    return load_settings(tmp_path)


@pytest.fixture
def app(settings):
    app = create_app(settings)
    app.config["TESTING"] = True
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def make_png(seed: int = 0, size=(40, 30)) -> bytes:
    import io

    from PIL import Image

    img = Image.new("L", size, color=seed % 256)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def admin(settings, client):
    from tutti_server.auth import set_password

    set_password(settings, "kapellmeister", "geheim123")
    r = client.post("/api/auth/login", json={"username": "kapellmeister", "password": "geheim123"})
    assert r.status_code == 204
    return client


@pytest.fixture
def services(settings, app):
    from tutti_server.db import Repos, connect
    from tutti_server.store import PageService, PageStore

    repos = Repos(connect(settings.db_path))
    yield repos, PageService(repos, PageStore(settings.data_dir))
    repos.conn.close()


def register(client, serial="JZ4E0800667221W000U9", model="PB700"):
    r = client.post("/api/device/register", json={"serial": serial, "model": model})
    assert r.status_code == 200, r.get_json()
    return r.get_json()


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def assign(repos, device_id, instruments):
    """Weist einem Gerät Stimmen zu – über einen Musiker, wie im Web (einer pro Gerät)."""
    dev = repos.devices.get(device_id)
    mid = dev.musician_id or repos.musicians.create(f"Musiker {device_id}").id
    repos.devices.assign(device_id, mid)
    repos.musicians.set_instruments(mid, instruments)
