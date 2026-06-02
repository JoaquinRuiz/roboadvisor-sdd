"""T046: endpoint /rebalance (LLM mockeado)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.common.domain import Explanation, ExplanationStatus
from src.persistence.db import DB_PATH_ENV


class _OkService:
    def explain_rebalance(self, profile, current, target, moves, trace_id=None):
        return Explanation(status=ExplanationStatus.OK, text_es="Movimientos.", model="m")


@pytest.fixture()
def app_deps(tmp_path, monkeypatch):
    monkeypatch.setenv(DB_PATH_ENV, str(tmp_path / "test.db"))
    from src.api.main import app
    from src.api.routes import get_explanation_service

    return app, get_explanation_service


def test_rebalance_needed_returns_moves_and_explanation(app_deps):
    app, svc = app_deps
    app.dependency_overrides[svc] = lambda: _OkService()
    try:
        client = TestClient(app)
        # MODERADO target: RENTA_FIJA 45, RV_GLOBAL 40, RV_EMERGENTES 10, MAT_PRIMAS 5
        body = {
            "profile": "MODERADO",
            "current": [
                {"asset_class": "RENTA_FIJA", "weight_pct": 30},
                {"asset_class": "RV_GLOBAL", "weight_pct": 55},
                {"asset_class": "RV_EMERGENTES", "weight_pct": 10},
                {"asset_class": "MAT_PRIMAS", "weight_pct": 5},
            ],
        }
        resp = client.post("/rebalance", json=body)
        assert resp.status_code == 200
        data = resp.json()
        assert data["needs_rebalance"] is True
        assert data["moves"]
        assert data["explanation"]["status"] == "OK"
        assert data["disclaimer"]
    finally:
        app.dependency_overrides.clear()


def test_rebalance_invalid_composition_returns_422(app_deps):
    app, svc = app_deps
    app.dependency_overrides[svc] = lambda: _OkService()
    try:
        client = TestClient(app)
        body = {
            "profile": "MODERADO",
            "current": [{"asset_class": "RENTA_FIJA", "weight_pct": 30}],  # suma != 100
        }
        resp = client.post("/rebalance", json=body)
        assert resp.status_code == 422
    finally:
        app.dependency_overrides.clear()
