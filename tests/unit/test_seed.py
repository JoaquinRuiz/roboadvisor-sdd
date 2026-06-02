"""T011: integridad de los datos semilla (SC-002, FR-006)."""

from __future__ import annotations

import pytest

from src.common.domain import RiskProfile
from src.common.seed import load_asset_classes, load_model_portfolios


def test_every_model_portfolio_sums_to_100():
    portfolios = load_model_portfolios()
    for profile, portfolio in portfolios.items():
        total = sum(portfolio.allocations.values())
        assert abs(total - 100.0) < 1e-6, f"{profile} sums to {total}"


def test_all_profiles_have_a_portfolio():
    portfolios = load_model_portfolios()
    assert set(portfolios) == set(RiskProfile)


def test_every_allocation_class_resolves_to_an_etf_with_single_currency():
    classes = load_asset_classes()
    portfolios = load_model_portfolios()
    for portfolio in portfolios.values():
        for class_id in portfolio.allocations:
            assert class_id in classes
            etf = classes[class_id].etf
            assert etf.yahoo_tickers, "ETF must pin at least one listing"
            assert etf.currency, "ETF must declare a single currency"


def test_portfolio_with_bad_sum_is_rejected(tmp_path, monkeypatch):
    import src.common.seed as seed_mod

    bad_universe = tmp_path / "u.yaml"
    bad_universe.write_text(
        "asset_classes:\n"
        "  - id: A\n    name: A\n    etf:\n      isin: X\n      name: a\n"
        "      yahoo_tickers: ['A.DE']\n      currency: EUR\n",
        encoding="utf-8",
    )
    bad_portfolios = tmp_path / "p.yaml"
    bad_portfolios.write_text("portfolios:\n  CONSERVADOR:\n    A: 90\n", encoding="utf-8")

    from src.config import (
        ApiConfig,
        Config,
        DataConfig,
        LLMConfig,
        MarketConfig,
        MetricsConfig,
        PersistenceConfig,
        ProfilingConfig,
        RebalancingConfig,
    )

    cfg = Config(
        profiling=ProfilingConfig(thresholds=[6, 11, 16]),
        metrics=MetricsConfig(),
        rebalancing=RebalancingConfig(),
        market=MarketConfig(),
        llm=LLMConfig(),
        data=DataConfig(etf_universe=str(bad_universe), model_portfolios=str(bad_portfolios)),
        persistence=PersistenceConfig(),
        api=ApiConfig(),
    )
    with pytest.raises(seed_mod.SeedError):
        load_model_portfolios(cfg)
