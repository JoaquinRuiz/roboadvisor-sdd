"""Cálculo determinista de métricas de cartera (FR-010/FR-011/FR-013).

Definiciones (research.md §2, clarificación 2026-06-02):
- retorno esperado = media de los retornos diarios × factor de anualización (252)
- volatilidad anualizada = desviación típica muestral de los retornos × √252
- máximo drawdown = mayor caída pico-valle del acumulado de la cartera
- correlaciones = matriz de correlación de Pearson entre los retornos de los activos

El cálculo es puro y determinista para una matriz de precios fija. Sin red, sin LLM.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime

import pandas as pd

from src.common.domain import ModelPortfolio, PortfolioMetrics, PriceSeries

TRADING_DAYS_PER_YEAR = 252


def _aligned_returns(prices: dict[str, PriceSeries]) -> pd.DataFrame:
    """DataFrame de retornos diarios alineados por fecha común (inner join)."""
    series = {}
    for class_id, ps in prices.items():
        if not ps.points:
            continue
        s = pd.Series(
            {pd.Timestamp(d): float(c) for d, c in ps.points if c is not None and c > 0}
        ).sort_index()
        if not s.empty:
            series[class_id] = s
    if not series:
        return pd.DataFrame()
    closes = pd.DataFrame(series).dropna(how="any")
    if len(closes) < 2:
        return pd.DataFrame()
    return closes.pct_change().dropna(how="any")


def compute_metrics(
    portfolio: ModelPortfolio,
    prices: dict[str, PriceSeries],
    window_years: int = 10,
    annualization_factor: int = TRADING_DAYS_PER_YEAR,
    as_of: datetime | None = None,
) -> PortfolioMetrics:
    as_of = as_of or datetime.now(UTC)
    warnings: list[str] = []

    # Detecta histórico insuficiente por activo (FR-010/FR-013) — no inventa valores.
    required_points = window_years * annualization_factor
    for class_id in portfolio.allocations:
        ps = prices.get(class_id)
        if ps is None or not ps.points:
            warnings.append(f"Sin datos de mercado para la clase '{class_id}'")
        elif len([c for _, c in ps.points if c and c > 0]) < required_points * 0.6:
            warnings.append(
                f"Histórico insuficiente para '{class_id}' "
                f"(se esperaban ~{window_years} años)"
            )

    returns = _aligned_returns(prices)
    if returns.empty:
        return PortfolioMetrics(
            expected_return_annual=float("nan"),
            volatility_annual=float("nan"),
            max_drawdown=float("nan"),
            correlations={},
            window_years=window_years,
            as_of=as_of,
            warnings=warnings or ["No hay suficientes datos para calcular métricas"],
        )

    # Pesos normalizados (de % a fracción) sobre las clases con datos.
    cols = list(returns.columns)
    raw_weights = {c: portfolio.allocations.get(c, 0.0) for c in cols}
    total_w = sum(raw_weights.values())
    if total_w <= 0:
        warnings.append("Ninguna clase con peso tiene datos de mercado")
        weights = pd.Series({c: 0.0 for c in cols})
    else:
        weights = pd.Series({c: raw_weights[c] / total_w for c in cols})

    port_returns = returns[cols].mul(weights, axis=1).sum(axis=1)

    expected_return_annual = float(port_returns.mean() * annualization_factor)
    volatility_annual = float(port_returns.std(ddof=1) * math.sqrt(annualization_factor))

    cumulative = (1.0 + port_returns).cumprod()
    running_max = cumulative.cummax()
    drawdown = cumulative / running_max - 1.0
    max_drawdown = float(drawdown.min())

    corr_df = returns[cols].corr()
    correlations = {
        c: {c2: float(corr_df.loc[c, c2]) for c2 in cols} for c in cols
    }

    return PortfolioMetrics(
        expected_return_annual=expected_return_annual,
        volatility_annual=volatility_annual,
        max_drawdown=max_drawdown,
        correlations=correlations,
        window_years=window_years,
        as_of=as_of,
        warnings=warnings,
    )
