"""T014: selección de cartera modelo por perfil (FR-005/FR-006)."""

from __future__ import annotations

from src.common.domain import RiskProfile
from src.portfolio.models import get_asset_classes, get_model_portfolio


def test_each_profile_maps_to_portfolio_summing_100():
    for profile in RiskProfile:
        portfolio = get_model_portfolio(profile)
        assert portfolio.profile == profile
        assert abs(sum(portfolio.allocations.values()) - 100.0) < 1e-6


def test_aggressive_has_more_equity_than_conservative():
    cons = get_model_portfolio(RiskProfile.CONSERVADOR)
    agg = get_model_portfolio(RiskProfile.AGRESIVO)
    cons_equity = cons.allocations.get("RV_GLOBAL", 0) + cons.allocations.get("RV_EMERGENTES", 0)
    agg_equity = agg.allocations.get("RV_GLOBAL", 0) + agg.allocations.get("RV_EMERGENTES", 0)
    assert agg_equity > cons_equity


def test_allocations_reference_known_classes():
    classes = get_asset_classes()
    for profile in RiskProfile:
        for class_id in get_model_portfolio(profile).allocations:
            assert class_id in classes
