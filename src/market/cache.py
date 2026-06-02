"""Caché local de precios en SQLite con TTL (FR-009/FR-012, Principio III).

Nunca se commitea (ver .gitignore). Permite operar offline con datos válidos.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, date, datetime, timedelta

from src.common.domain import PriceSeries, PriceSource


class PriceCache:
    def __init__(self, conn: sqlite3.Connection, ttl_hours: int = 24):
        self.conn = conn
        self.ttl = timedelta(hours=ttl_hours)

    def get(self, ticker: str, *, ignore_ttl: bool = False) -> PriceSeries | None:
        row = self.conn.execute(
            "SELECT * FROM price_cache WHERE ticker = ?", (ticker,)
        ).fetchone()
        if row is None:
            return None
        fetched_at = datetime.fromisoformat(row["fetched_at"])
        fresh = datetime.now(UTC) - fetched_at < self.ttl
        if not fresh and not ignore_ttl:
            return None
        return self._deserialize(row, fresh)

    def get_stale(self, ticker: str) -> PriceSeries | None:
        """Devuelve datos aunque hayan expirado (modo offline)."""
        return self.get(ticker, ignore_ttl=True)

    def put(self, series: PriceSeries) -> None:
        points = [[d.isoformat(), c] for d, c in series.points]
        self.conn.execute(
            "INSERT OR REPLACE INTO price_cache "
            "(ticker, series_json, as_of, fetched_at, source) VALUES (?, ?, ?, ?, ?)",
            (
                series.ticker,
                json.dumps({"currency": series.currency, "points": points}),
                series.as_of.isoformat(),
                datetime.now(UTC).isoformat(),
                series.source.value,
            ),
        )
        self.conn.commit()

    @staticmethod
    def _deserialize(row: sqlite3.Row, fresh: bool) -> PriceSeries:
        payload = json.loads(row["series_json"])
        points = [(date.fromisoformat(d), float(c)) for d, c in payload["points"]]
        return PriceSeries(
            ticker=row["ticker"],
            currency=payload["currency"],
            points=points,
            as_of=datetime.fromisoformat(row["as_of"]),
            # Si servimos desde caché, marcamos el origen como CACHE.
            source=PriceSource.CACHE,
        )
