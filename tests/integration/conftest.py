"""Fixtures de integración: aíslan la base de datos local en un fichero temporal."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.persistence.db import DB_PATH_ENV


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv(DB_PATH_ENV, str(tmp_path / "test.db"))
    from src.api.main import app

    return TestClient(app)
