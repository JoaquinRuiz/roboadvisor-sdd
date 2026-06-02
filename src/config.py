"""Carga de configuración desde config.yaml.

La configuración externaliza umbrales y parámetros para mantener la trazabilidad
(Principio V): toda decisión puede reconstruirse a partir de estos valores.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "config.yaml"


@dataclass(frozen=True)
class ProfilingConfig:
    thresholds: list[int]


@dataclass(frozen=True)
class MetricsConfig:
    window_years: int = 10
    annualization_factor: int = 252


@dataclass(frozen=True)
class RebalancingConfig:
    threshold_pp: float = 5.0


@dataclass(frozen=True)
class MarketConfig:
    cache_ttl_hours: int = 24
    cache_db_path: str = "data/cache/roboadvisor.db"


@dataclass(frozen=True)
class LLMConfig:
    base_url: str = "http://localhost:11434"
    model: str = "llama3.1:8b"
    timeout_s: int = 30


@dataclass(frozen=True)
class DataConfig:
    etf_universe: str = "data/etf_universe.yaml"
    model_portfolios: str = "data/model_portfolios.yaml"


@dataclass(frozen=True)
class PersistenceConfig:
    db_path: str = "data/cache/roboadvisor.db"


@dataclass(frozen=True)
class ApiConfig:
    host: str = "127.0.0.1"
    port: int = 8000


@dataclass(frozen=True)
class Config:
    profiling: ProfilingConfig
    metrics: MetricsConfig = field(default_factory=MetricsConfig)
    rebalancing: RebalancingConfig = field(default_factory=RebalancingConfig)
    market: MarketConfig = field(default_factory=MarketConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    data: DataConfig = field(default_factory=DataConfig)
    persistence: PersistenceConfig = field(default_factory=PersistenceConfig)
    api: ApiConfig = field(default_factory=ApiConfig)


def load_config(path: str | Path | None = None) -> Config:
    """Carga la configuración desde un YAML, con valores por defecto razonables."""
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}

    return Config(
        profiling=ProfilingConfig(
            thresholds=list(raw.get("profiling", {}).get("thresholds", [6, 11, 16]))
        ),
        metrics=MetricsConfig(**raw.get("metrics", {})),
        rebalancing=RebalancingConfig(**raw.get("rebalancing", {})),
        market=MarketConfig(**raw.get("market", {})),
        llm=LLMConfig(**raw.get("llm", {})),
        data=DataConfig(**raw.get("data", {})),
        persistence=PersistenceConfig(**raw.get("persistence", {})),
        api=ApiConfig(**raw.get("api", {})),
    )


@lru_cache(maxsize=1)
def get_config() -> Config:
    return load_config()
