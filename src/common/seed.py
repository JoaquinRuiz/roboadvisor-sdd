"""Carga y validación de datos semilla: universo de ETFs y carteras modelo."""

from __future__ import annotations

from pathlib import Path

import yaml

from src.common.domain import AssetClass, ETFRef, ModelPortfolio, RiskProfile
from src.config import REPO_ROOT, Config, get_config

ALLOCATION_TOLERANCE = 1e-6


class SeedError(ValueError):
    """Datos semilla inválidos (p. ej. una cartera que no suma 100%)."""


def _resolve(path_str: str) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else REPO_ROOT / p


def load_asset_classes(config: Config | None = None) -> dict[str, AssetClass]:
    config = config or get_config()
    raw = yaml.safe_load(_resolve(config.data.etf_universe).read_text(encoding="utf-8"))
    classes: dict[str, AssetClass] = {}
    for entry in raw.get("asset_classes", []):
        etf_raw = entry["etf"]
        tickers = list(etf_raw.get("yahoo_tickers", []))
        if not tickers:
            raise SeedError(f"Asset class {entry['id']} has no yahoo_tickers")
        etf = ETFRef(
            isin=etf_raw["isin"],
            name=etf_raw["name"],
            yahoo_tickers=tickers,
            currency=etf_raw["currency"],
            stooq_symbol=etf_raw.get("stooq_symbol"),
        )
        classes[entry["id"]] = AssetClass(id=entry["id"], name=entry["name"], etf=etf)
    if not classes:
        raise SeedError("ETF universe is empty")
    return classes


def load_model_portfolios(config: Config | None = None) -> dict[RiskProfile, ModelPortfolio]:
    config = config or get_config()
    raw = yaml.safe_load(_resolve(config.data.model_portfolios).read_text(encoding="utf-8"))
    asset_classes = load_asset_classes(config)
    portfolios: dict[RiskProfile, ModelPortfolio] = {}

    for profile_name, allocations in raw.get("portfolios", {}).items():
        profile = RiskProfile(profile_name)
        alloc = {str(k): float(v) for k, v in allocations.items()}

        total = sum(alloc.values())
        if abs(total - 100.0) > ALLOCATION_TOLERANCE:
            raise SeedError(
                f"Model portfolio {profile_name} allocations sum to {total}, expected 100"
            )
        unknown = set(alloc) - set(asset_classes)
        if unknown:
            raise SeedError(f"Model portfolio {profile_name} references unknown classes: {unknown}")

        portfolios[profile] = ModelPortfolio(profile=profile, allocations=alloc)

    missing = set(RiskProfile) - set(portfolios)
    if missing:
        raise SeedError(f"Missing model portfolios for profiles: {missing}")

    return portfolios
