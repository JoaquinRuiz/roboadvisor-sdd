"""T028: métricas deterministas y casos límite (FR-010/FR-011/FR-013, SC-003)."""

from __future__ import annotations

import math
from datetime import UTC, date, datetime, timedelta

from src.common.domain import ModelPortfolio, PriceSeries, PriceSource, RiskProfile
from src.portfolio.metrics import compute_metrics


def _series(closes, start=date(2020, 1, 1), ticker="X", currency="EUR"):
    points = [(start + timedelta(days=i), c) for i, c in enumerate(closes)]
    return PriceSeries(
        ticker=ticker,
        currency=currency,
        points=points,
        as_of=datetime.now(UTC),
        source=PriceSource.CACHE,
    )


def test_metrics_are_deterministic():
    portfolio = ModelPortfolio(RiskProfile.MODERADO, {"A": 50.0, "B": 50.0})
    prices = {
        "A": _series([100, 101, 102, 103, 104, 105], ticker="A"),
        "B": _series([50, 50.5, 50.2, 50.8, 51.0, 51.3], ticker="B"),
    }
    m1 = compute_metrics(portfolio, prices, window_years=10)
    m2 = compute_metrics(portfolio, prices, window_years=10)
    assert m1.expected_return_annual == m2.expected_return_annual
    assert m1.volatility_annual == m2.volatility_annual
    assert m1.max_drawdown == m2.max_drawdown


def test_expected_return_matches_mean_times_252():
    # Serie con retorno diario constante de 1% → media diaria = 0.01.
    closes = [100 * (1.01**i) for i in range(11)]
    portfolio = ModelPortfolio(RiskProfile.AGRESIVO, {"A": 100.0})
    prices = {"A": _series(closes, ticker="A")}
    m = compute_metrics(portfolio, prices, annualization_factor=252)
    assert math.isclose(m.expected_return_annual, 0.01 * 252, rel_tol=1e-9)
    # Retorno constante → volatilidad ~0.
    assert m.volatility_annual < 1e-9


def test_max_drawdown_is_negative_on_decline():
    closes = [100, 110, 120, 90, 95]  # caída de 120 a 90
    portfolio = ModelPortfolio(RiskProfile.DINAMICO, {"A": 100.0})
    prices = {"A": _series(closes, ticker="A")}
    m = compute_metrics(portfolio, prices)
    assert m.max_drawdown < 0
    assert math.isclose(m.max_drawdown, 90 / 120 - 1, rel_tol=1e-9)


def test_correlation_matrix_diagonal_is_one():
    portfolio = ModelPortfolio(RiskProfile.MODERADO, {"A": 50.0, "B": 50.0})
    prices = {
        "A": _series([100, 101, 102, 103, 104], ticker="A"),
        "B": _series([10, 11, 12, 13, 14], ticker="B"),
    }
    m = compute_metrics(portfolio, prices)
    assert math.isclose(m.correlations["A"]["A"], 1.0, rel_tol=1e-9)
    assert math.isclose(m.correlations["B"]["B"], 1.0, rel_tol=1e-9)


def test_missing_data_produces_warning_not_fabricated_value():
    portfolio = ModelPortfolio(RiskProfile.MODERADO, {"A": 50.0, "B": 50.0})
    prices = {"A": _series([100, 101, 102], ticker="A")}  # falta B
    m = compute_metrics(portfolio, prices)
    assert any("B" in w for w in m.warnings)


def test_empty_prices_returns_nan_with_warning():
    portfolio = ModelPortfolio(RiskProfile.CONSERVADOR, {"A": 100.0})
    m = compute_metrics(portfolio, {})
    assert math.isnan(m.expected_return_annual)
    assert m.warnings


def test_short_history_flags_insufficient_history():
    portfolio = ModelPortfolio(RiskProfile.AGRESIVO, {"A": 100.0})
    prices = {"A": _series([100, 101, 102, 103], ticker="A")}  # << 10 años
    m = compute_metrics(portfolio, prices, window_years=10)
    assert any("insuficiente" in w.lower() for w in m.warnings)


def test_non_positive_prices_ignored():
    portfolio = ModelPortfolio(RiskProfile.MODERADO, {"A": 100.0})
    prices = {"A": _series([100, 0, -5, 101, 102], ticker="A")}
    m = compute_metrics(portfolio, prices)
    assert not math.isnan(m.expected_return_annual)


def test_empty_points_series_is_skipped():
    portfolio = ModelPortfolio(RiskProfile.MODERADO, {"A": 100.0})
    empty = PriceSeries("A", "EUR", [], datetime.now(UTC), PriceSource.CACHE)
    m = compute_metrics(portfolio, {"A": empty})
    assert math.isnan(m.expected_return_annual)
    assert m.warnings


def test_single_common_date_yields_no_returns():
    portfolio = ModelPortfolio(RiskProfile.MODERADO, {"A": 100.0})
    prices = {"A": _series([100], ticker="A")}  # un solo punto → sin retornos
    m = compute_metrics(portfolio, prices)
    assert math.isnan(m.expected_return_annual)


def test_zero_weight_classes_with_data_warns():
    # La clase con datos tiene peso 0 → total de pesos 0 sobre clases con datos.
    portfolio = ModelPortfolio(RiskProfile.MODERADO, {"A": 0.0})
    prices = {"A": _series([100, 101, 102, 103], ticker="A")}
    m = compute_metrics(portfolio, prices)
    assert any("peso" in w.lower() for w in m.warnings)
