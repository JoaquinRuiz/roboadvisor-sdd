"""T030: cascada de proveedores + validación de precios (research §1)."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from src.common.domain import ETFRef, PriceSeries, PriceSource
from src.market.cache import PriceCache
from src.market.provider import (
    CachingPriceProvider,
    MarketDataUnavailable,
    sanitize_points,
)
from src.persistence.db import get_connection

ETF = ETFRef(
    isin="IE00TEST",
    name="Test ETF",
    yahoo_tickers=["T.DE"],
    currency="EUR",
    stooq_symbol="t.de",
)


@pytest.fixture()
def cache():
    conn = get_connection(":memory:")
    yield PriceCache(conn, ttl_hours=24)
    conn.close()


def _series(source=PriceSource.YFINANCE, ticker="T.DE"):
    return PriceSeries(
        ticker=ticker,
        currency="EUR",
        points=[(date(2024, 1, 1), 100.0)],
        as_of=datetime.now(UTC),
        source=source,
    )


class _OkProvider:
    def __init__(self, series):
        self.series = series
        self.calls = 0

    def get_prices(self, etf, start, end):
        self.calls += 1
        return self.series


class _FailProvider:
    def __init__(self):
        self.calls = 0

    def get_prices(self, etf, start, end):
        self.calls += 1
        raise MarketDataUnavailable("boom")


def test_sanitize_drops_non_positive():
    points = [(date(2024, 1, 1), 100.0), (date(2024, 1, 2), 0.0), (date(2024, 1, 3), -2.0)]
    clean, warnings = sanitize_points(points)
    assert len(clean) == 1
    assert warnings


def test_fallback_cascade_uses_second_provider(cache):
    fail = _FailProvider()
    ok = _OkProvider(_series(source=PriceSource.STOOQ))
    provider = CachingPriceProvider(cache, providers=[fail, ok])
    series = provider.get_prices(ETF, date(2014, 1, 1), date(2024, 1, 1))
    assert fail.calls == 1 and ok.calls == 1
    assert series.points


def test_cache_short_circuits_providers(cache):
    ok = _OkProvider(_series())
    provider = CachingPriceProvider(cache, providers=[ok])
    provider.get_prices(ETF, date(2014, 1, 1), date(2024, 1, 1))  # popul. cache
    ok.calls = 0
    provider.get_prices(ETF, date(2014, 1, 1), date(2024, 1, 1))  # served from cache
    assert ok.calls == 0


def test_all_providers_fail_raises(cache):
    provider = CachingPriceProvider(cache, providers=[_FailProvider(), _FailProvider()])
    with pytest.raises(MarketDataUnavailable):
        provider.get_prices(ETF, date(2014, 1, 1), date(2024, 1, 1))
