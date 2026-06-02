"""T031: endpoint /metrics (datos mockeados, sin red)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from src.common.domain import PriceSeries, PriceSource
from src.persistence.db import DB_PATH_ENV


def _series(ticker):
    points = [(date(2015, 1, 1) + timedelta(days=i), 100 + i * 0.1) for i in range(2000)]
    return PriceSeries(
        ticker=ticker,
        currency="EUR",
        points=points,
        as_of=datetime.now(UTC),
        source=PriceSource.CACHE,
    )


class _FakeProvider:
    def get_prices(self, etf, start, end):
        return _series(etf.primary_ticker)


class _EmptyProvider:
    def get_prices(self, etf, start, end):
        from src.market.provider import MarketDataUnavailable

        raise MarketDataUnavailable("no data")


@pytest.fixture()
def app_with_fake_provider(tmp_path, monkeypatch):
    monkeypatch.setenv(DB_PATH_ENV, str(tmp_path / "test.db"))
    from src.api.main import app
    from src.api.routes import get_price_provider

    return app, get_price_provider


def test_metrics_returns_full_payload_with_disclaimer(app_with_fake_provider):
    app, dep = app_with_fake_provider
    app.dependency_overrides[dep] = lambda: _FakeProvider()
    try:
        client = TestClient(app)
        resp = client.post("/metrics", json={"profile": "MODERADO"})
        assert resp.status_code == 200
        data = resp.json()
        assert "expected_return_annual" in data
        assert "volatility_annual" in data
        assert "max_drawdown" in data
        assert data["correlations"]
        assert data["window_years"] == 10
        assert data["as_of"]
        assert data["disclaimer"]
    finally:
        app.dependency_overrides.clear()


def test_metrics_returns_503_when_no_data(app_with_fake_provider):
    app, dep = app_with_fake_provider
    app.dependency_overrides[dep] = lambda: _EmptyProvider()
    try:
        client = TestClient(app)
        resp = client.post("/metrics", json={"profile": "MODERADO"})
        assert resp.status_code == 503
    finally:
        app.dependency_overrides.clear()
