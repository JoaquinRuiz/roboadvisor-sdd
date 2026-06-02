"""Esquemas pydantic de request/response de la API (contracts/openapi.yaml)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from src.common.domain import ExplanationStatus, RiskProfile


class AnswerOptionSchema(BaseModel):
    id: str
    label: str
    score: int


class QuestionSchema(BaseModel):
    id: str
    dimension: str
    text: str
    options: list[AnswerOptionSchema]
    required: bool = True


class QuestionnaireSchema(BaseModel):
    disclaimer: str
    questions: list[QuestionSchema]


class QuestionnaireResponseSchema(BaseModel):
    answers: dict[str, str] = Field(..., description="question_id -> option_id")


class ProfileResultSchema(BaseModel):
    profile: RiskProfile
    score: int
    trace_id: str
    disclaimer: str


class AllocationItem(BaseModel):
    asset_class: str
    etf_isin: str
    etf_name: str
    weight_pct: float


class PortfolioSchema(BaseModel):
    profile: RiskProfile
    allocations: list[AllocationItem]
    disclaimer: str


class ProfileRequest(BaseModel):
    profile: RiskProfile


class MetricsSchema(BaseModel):
    profile: RiskProfile
    expected_return_annual: float
    volatility_annual: float
    max_drawdown: float
    correlations: dict[str, dict[str, float]]
    window_years: int
    as_of: str
    warnings: list[str] = []
    disclaimer: str


class ExplanationRequest(BaseModel):
    profile: RiskProfile
    trace_id: str | None = None


class ExplanationSchema(BaseModel):
    status: ExplanationStatus
    text_es: str | None = None
    model: str | None = None
    trace_id: str | None = None
    disclaimer: str


class CurrentWeightItem(BaseModel):
    asset_class: str
    weight_pct: float


class RebalanceRequest(BaseModel):
    profile: RiskProfile
    current: list[CurrentWeightItem]
    threshold_pp: float | None = None


class MoveItem(BaseModel):
    asset_class: str
    delta_pp: float


class RebalanceAnalysisSchema(BaseModel):
    needs_rebalance: bool
    threshold_pp: float
    moves: list[MoveItem]
    explanation: ExplanationSchema | None = None
    disclaimer: str


class ErrorSchema(BaseModel):
    code: str
    message: str
