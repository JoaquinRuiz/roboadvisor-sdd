"""T024: privacidad local (FR-023/FR-024, SC-005). Ningún dato de perfil sale."""

from __future__ import annotations

import socket

from fastapi.testclient import TestClient

from src.config import get_config
from src.persistence.db import DB_PATH_ENV, get_connection


def test_api_host_is_loopback():
    assert get_config().api.host == "127.0.0.1"


def test_profile_flow_requires_no_network(tmp_path, monkeypatch):
    monkeypatch.setenv(DB_PATH_ENV, str(tmp_path / "test.db"))

    # Bloquea cualquier intento de conexión de red durante el flujo de perfil.
    def _no_network(*args, **kwargs):
        raise AssertionError("Network access attempted during profile flow")

    monkeypatch.setattr(socket.socket, "connect", _no_network)

    from src.api.main import app

    client = TestClient(app)
    resp = client.post(
        "/profile",
        json={
            "answers": {
                "horizonte": "h2",
                "tolerancia": "t3",
                "objetivo": "o2",
                "experiencia": "e2",
            }
        },
    )
    assert resp.status_code == 200


def test_profile_persisted_only_in_local_sqlite(tmp_path, monkeypatch):
    db_file = tmp_path / "local.db"
    monkeypatch.setenv(DB_PATH_ENV, str(db_file))
    from src.api.main import app

    client = TestClient(app)
    client.post(
        "/profile",
        json={
            "answers": {
                "horizonte": "h1",
                "tolerancia": "t1",
                "objetivo": "o1",
                "experiencia": "e1",
            }
        },
    )
    # El perfil quedó en el fichero SQLite local, no en ningún servicio externo.
    assert db_file.exists()
    conn = get_connection(str(db_file))
    try:
        count = conn.execute("SELECT COUNT(*) FROM user_profiles").fetchone()[0]
        assert count == 1
    finally:
        conn.close()
