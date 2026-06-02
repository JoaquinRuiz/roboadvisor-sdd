"""Tipos de dominio compartidos.

Estos tipos son la frontera entre la capa de decisión determinista y los
adaptadores (API/UI/explicación). No dependen de FastAPI, Streamlit ni del LLM.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum


class RiskProfile(str, Enum):
    CONSERVADOR = "CONSERVADOR"
    MODERADO = "MODERADO"
    DINAMICO = "DINAMICO"
    AGRESIVO = "AGRESIVO"


class PriceSource(str, Enum):
    YFINANCE = "YFINANCE"
    STOOQ = "STOOQ"
    CSV = "CSV"
    CACHE = "CACHE"


class ExplanationStatus(str, Enum):
    OK = "OK"
    UNAVAILABLE = "UNAVAILABLE"
    TIMEOUT = "TIMEOUT"


@dataclass(frozen=True)
class ETFRef:
    isin: str
    name: str
    yahoo_tickers: list[str]
    currency: str
    stooq_symbol: str | None = None

    @property
    def primary_ticker(self) -> str:
        return self.yahoo_tickers[0]


@dataclass(frozen=True)
class AssetClass:
    id: str
    name: str
    etf: ETFRef


@dataclass(frozen=True)
class ModelPortfolio:
    profile: RiskProfile
    # asset_class_id -> weight in percent (sums to 100)
    allocations: dict[str, float]


@dataclass(frozen=True)
class PriceSeries:
    ticker: str
    currency: str
    points: list[tuple[date, float]]
    as_of: datetime
    source: PriceSource

    @property
    def closes(self) -> list[float]:
        return [c for _, c in self.points]


@dataclass(frozen=True)
class PortfolioMetrics:
    expected_return_annual: float
    volatility_annual: float
    max_drawdown: float
    correlations: dict[str, dict[str, float]]
    window_years: int
    as_of: datetime
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RebalanceMove:
    asset_class: str
    delta_pp: float  # target - current; positivo = aumentar, negativo = reducir


@dataclass(frozen=True)
class RebalanceAnalysis:
    needs_rebalance: bool
    threshold_pp: float
    moves: list[RebalanceMove]


@dataclass(frozen=True)
class Explanation:
    status: ExplanationStatus
    text_es: str | None = None
    model: str | None = None
    trace_id: str | None = None


@dataclass(frozen=True)
class DecisionTrace:
    """Encadena respuestas → perfil → cartera → métricas → explicación.

    Garantiza la explicabilidad/trazabilidad (Principio V): toda recomendación
    puede reconstruirse a partir de esta traza.
    """

    trace_id: str
    response_id: str
    profile: RiskProfile
    score: int
    rule_version: str
    portfolio: ModelPortfolio
    metrics: PortfolioMetrics | None = None
    explanation_id: str | None = None
