"""T054: el disclaimer aparece en toda respuesta de la API (FR-022, SC-007)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from src.common.disclaimer import DISCLAIMER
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
        return Explanation(status=ExplanationStatus.OK, text_es="x", trace_id=trace_id)

    def explain_rebalance(self, profile, current, target, moves, trace_id=None):
        return Explanation(status=ExplanationStatus.OK, text_es="x")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv(DB_PATH_ENV, str(tmp_path / "test.db"))
    from src.api.main import app
    from src.api.routes import get_explanation_service, get_price_provider

    app.dependency_overrides[get_price_provider] = lambda: _FakeProvider()
    app.dependency_overrides[get_explanation_service] = lambda: _OkService()
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_disclaimer_on_every_recommendation_surface(client):
    assert client.get("/questionnaire").json()["disclaimer"] == DISCLAIMER

    profile = client.post(
        "/profile",
        json={
            "answers": {
                "horizonte": "h3",
                "tolerancia": "t4",
                "objetivo": "o3",
                "experiencia": "e3",
            }
        },
    )
    assert profile.json()["disclaimer"] == DISCLAIMER

    portfolio = client.post("/portfolio", json={"profile": "MODERADO"})
    assert portfolio.json()["disclaimer"] == DISCLAIMER
    metrics = client.post("/metrics", json={"profile": "MODERADO"})
    assert metrics.json()["disclaimer"] == DISCLAIMER
    assert (
        client.post("/explanation", json={"profile": "MODERADO"}).json()["disclaimer"] == DISCLAIMER
    )

    rebal = client.post(
        "/rebalance",
        json={
            "profile": "MODERADO",
            "current": [
                {"asset_class": "RENTA_FIJA", "weight_pct": 30},
                {"asset_class": "RV_GLOBAL", "weight_pct": 55},
                {"asset_class": "RV_EMERGENTES", "weight_pct": 10},
                {"asset_class": "MAT_PRIMAS", "weight_pct": 5},
            ],
        },
    )
    assert rebal.json()["disclaimer"] == DISCLAIMER
