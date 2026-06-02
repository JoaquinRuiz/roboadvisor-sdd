"""T039: endpoint /explanation (Ollama y provider mockeados)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from src.common.domain import Explanation, ExplanationStatus, PriceSeries, PriceSource
from src.persistence.db import DB_PATH_ENV


def _series(ticker):
    points = [(date(2015, 1, 1) + timedelta(days=i), 100 + i * 0.1) for i in range(2000)]
    return PriceSeries(ticker, "EUR", points, datetime.now(UTC), PriceSource.CACHE)


class _FakeProvider:
    def get_prices(self, etf, start, end):
        return _series(etf.primary_ticker)


class _OkService:
    def explain(self, profile, portfolio, metrics, trace_id=None):
        return Explanation(
            status=ExplanationStatus.OK, text_es="Explicación.", model="m", trace_id=trace_id
        )


class _DownService:
    def explain(self, profile, portfolio, metrics, trace_id=None):
        return Explanation(status=ExplanationStatus.UNAVAILABLE, trace_id=trace_id)


@pytest.fixture()
def app_deps(tmp_path, monkeypatch):
    monkeypatch.setenv(DB_PATH_ENV, str(tmp_path / "test.db"))
    from src.api.main import app
    from src.api.routes import get_explanation_service, get_price_provider

    return app, get_price_provider, get_explanation_service


def test_explanation_ok(app_deps):
    app, prov, svc = app_deps
    app.dependency_overrides[prov] = lambda: _FakeProvider()
    app.dependency_overrides[svc] = lambda: _OkService()
    try:
        client = TestClient(app)
        resp = client.post("/explanation", json={"profile": "MODERADO"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "OK"
        assert data["text_es"]
        assert data["disclaimer"]
    finally:
        app.dependency_overrides.clear()


def test_explanation_unavailable_still_200(app_deps):
    app, prov, svc = app_deps
    app.dependency_overrides[prov] = lambda: _FakeProvider()
    app.dependency_overrides[svc] = lambda: _DownService()
    try:
        client = TestClient(app)
        resp = client.post("/explanation", json={"profile": "MODERADO"})
        assert resp.status_code == 200
        assert resp.json()["status"] == "UNAVAILABLE"
    finally:
        app.dependency_overrides.clear()
