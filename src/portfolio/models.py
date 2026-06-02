"""Resolución de la cartera modelo para un perfil (FR-005, FR-007)."""

from __future__ import annotations

from src.common.domain import AssetClass, ModelPortfolio, RiskProfile
from src.common.seed import load_asset_classes, load_model_portfolios
from src.config import Config


def get_model_portfolio(profile: RiskProfile, config: Config | None = None) -> ModelPortfolio:
    portfolios = load_model_portfolios(config)
    return portfolios[profile]


def get_asset_classes(config: Config | None = None) -> dict[str, AssetClass]:
    return load_asset_classes(config)
