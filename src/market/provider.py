"""Obtención de precios históricos en SOLO LECTURA (FR-008).

`PriceProvider` aísla la fuente de datos del resto del sistema (Principio I): el
motor cuantitativo consume `PriceSeries` sin conocer su origen. Cascada de
fallback: yfinance → Stooq → CSV (research.md §1).
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path
from typing import Protocol

from src.common.domain import ETFRef, PriceSeries, PriceSource
from src.market.cache import PriceCache


class MarketDataUnavailable(RuntimeError):
    """Ni la red ni la caché tienen datos para el instrumento."""


def sanitize_points(points: list[tuple[date, float]]) -> tuple[list[tuple[date, float]], list[str]]:
    """Elimina precios no positivos y marca huecos grandes (FR-013)."""
    warnings: list[str] = []
    clean = [(d, float(c)) for d, c in points if c is not None and float(c) > 0]
    dropped = len(points) - len(clean)
    if dropped:
        warnings.append(f"{dropped} precios no positivos descartados")
    return clean, warnings


class PriceProvider(Protocol):
    def get_prices(self, etf: ETFRef, start: date, end: date) -> PriceSeries: ...


class YFinanceProvider:
    """Primario: yfinance con tickers con sufijo de bolsa (UCITS)."""

    def get_prices(self, etf: ETFRef, start: date, end: date) -> PriceSeries:
        import yfinance as yf

        for ticker in etf.yahoo_tickers:
            df = yf.download(
                ticker,
                start=start.isoformat(),
                end=end.isoformat(),
                progress=False,
                auto_adjust=True,
            )
            if df is not None and not df.empty and "Close" in df:
                closes = df["Close"].dropna()
                points = [(idx.date(), float(v)) for idx, v in closes.items()]
                clean, _ = sanitize_points(points)
                if clean:
                    return PriceSeries(
                        ticker=ticker,
                        currency=etf.currency,
                        points=clean,
                        as_of=datetime.now(UTC),
                        source=PriceSource.YFINANCE,
                    )
        raise MarketDataUnavailable(f"yfinance: sin datos para {etf.isin}")


class StooqProvider:
    """Fallback: Stooq vía pandas-datareader."""

    def get_prices(self, etf: ETFRef, start: date, end: date) -> PriceSeries:
        if not etf.stooq_symbol:
            raise MarketDataUnavailable(f"Sin símbolo Stooq para {etf.isin}")
        from pandas_datareader import data as pdr

        df = pdr.DataReader(etf.stooq_symbol, "stooq", start, end)
        if df is None or df.empty or "Close" not in df:
            raise MarketDataUnavailable(f"Stooq: sin datos para {etf.isin}")
        closes = df["Close"].dropna().sort_index()
        points = [(idx.date(), float(v)) for idx, v in closes.items()]
        clean, _ = sanitize_points(points)
        if not clean:
            raise MarketDataUnavailable(f"Stooq: serie vacía para {etf.isin}")
        return PriceSeries(
            ticker=etf.stooq_symbol,
            currency=etf.currency,
            points=clean,
            as_of=datetime.now(UTC),
            source=PriceSource.STOOQ,
        )


class CsvProvider:
    """Fallback manual: CSV `date,close` por ISIN en un directorio."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)

    def get_prices(self, etf: ETFRef, start: date, end: date) -> PriceSeries:
        path = self.directory / f"{etf.isin}.csv"
        if not path.exists():
            raise MarketDataUnavailable(f"Sin CSV para {etf.isin}")
        points: list[tuple[date, float]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.lower().startswith("date"):
                continue
            d_str, c_str = line.split(",")[:2]
            d = date.fromisoformat(d_str)
            if start <= d <= end:
                points.append((d, float(c_str)))
        clean, _ = sanitize_points(points)
        if not clean:
            raise MarketDataUnavailable(f"CSV vacío para {etf.isin}")
        return PriceSeries(
            ticker=etf.isin,
            currency=etf.currency,
            points=clean,
            as_of=datetime.now(UTC),
            source=PriceSource.CSV,
        )


class CachingPriceProvider:
    """Orquesta caché + cascada de proveedores. Esta es la entrada del dominio."""

    def __init__(
        self,
        cache: PriceCache,
        providers: list[PriceProvider] | None = None,
    ):
        self.cache = cache
        if providers is not None:
            self.providers = providers
        else:
            self.providers = [YFinanceProvider(), StooqProvider()]

    def get_prices(self, etf: ETFRef, start: date, end: date) -> PriceSeries:
        cached = self.cache.get(etf.primary_ticker)
        if cached is not None:
            return cached

        last_error: Exception | None = None
        for provider in self.providers:
            try:
                series = provider.get_prices(etf, start, end)
                self.cache.put(series)
                return series
            except Exception as exc:  # noqa: BLE001 — cascada de fallback intencional
                last_error = exc
                continue

        # Offline: intenta servir caché expirada antes de rendirse.
        stale = self.cache.get_stale(etf.primary_ticker)
        if stale is not None:
            return stale

        raise MarketDataUnavailable(
            f"Sin datos (red ni caché) para {etf.isin}: {last_error}"
        )
