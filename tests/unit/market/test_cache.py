"""T029: caché de precios con TTL (FR-009/FR-012)."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from src.common.domain import PriceSeries, PriceSource
from src.market.cache import PriceCache
from src.persistence.db import get_connection


@pytest.fixture()
def conn():
    c = get_connection(":memory:")
    yield c
    c.close()


def _series(ticker="A.DE"):
    return PriceSeries(
        ticker=ticker,
        currency="EUR",
        points=[(date(2024, 1, 1), 100.0), (date(2024, 1, 2), 101.0)],
        as_of=datetime.now(UTC),
        source=PriceSource.YFINANCE,
    )


def test_put_then_get_hits_within_ttl(conn):
    cache = PriceCache(conn, ttl_hours=24)
    cache.put(_series())
    got = cache.get("A.DE")
    assert got is not None
    assert got.source == PriceSource.CACHE
    assert len(got.points) == 2


def test_get_miss_after_ttl_expired(conn):
    cache = PriceCache(conn, ttl_hours=0)  # TTL inmediato → siempre expirado
    cache.put(_series())
    assert cache.get("A.DE") is None


def test_get_stale_returns_data_offline(conn):
    cache = PriceCache(conn, ttl_hours=0)
    cache.put(_series())
    stale = cache.get_stale("A.DE")
    assert stale is not None
    assert stale.as_of is not None  # se conserva la fecha de los datos (FR-012)


def test_get_unknown_ticker_returns_none(conn):
    cache = PriceCache(conn, ttl_hours=24)
    assert cache.get("UNKNOWN") is None
