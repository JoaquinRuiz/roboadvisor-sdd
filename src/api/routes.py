"""Endpoints FastAPI. La API es un adaptador: orquesta el dominio determinista
y la capa de explicación, pero no contiene reglas financieras propias.
"""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException

from src.api import schemas
from src.common.disclaimer import DISCLAIMER
from src.common.domain import DecisionTrace, ModelPortfolio, RiskProfile
from src.config import get_config
from src.explanation.client import OllamaClient
from src.explanation.service import ExplanationService
from src.market.cache import PriceCache
from src.market.provider import CachingPriceProvider, MarketDataUnavailable
from src.persistence import db
from src.portfolio import rebalancing
from src.portfolio.metrics import compute_metrics
from src.portfolio.models import get_asset_classes, get_model_portfolio
from src.profiling.questionnaire import get_questionnaire
from src.profiling.scoring import (
    RULE_VERSION,
    IncompleteQuestionnaire,
    compute_score,
    score_to_profile,
)

router = APIRouter()


def get_price_provider() -> CachingPriceProvider:
    """Dependencia inyectable. Los tests la sobrescriben para evitar la red."""
    config = get_config()
    conn = db.get_connection()
    cache = PriceCache(conn, ttl_hours=config.market.cache_ttl_hours)
    return CachingPriceProvider(cache)


def get_explanation_service() -> ExplanationService:
    """Dependencia inyectable. Los tests la sobrescriben con un cliente mockeado."""
    config = get_config()
    client = OllamaClient(
        base_url=config.llm.base_url, model=config.llm.model, timeout_s=config.llm.timeout_s
    )
    return ExplanationService(client, model_name=config.llm.model)


def _compute_metrics_for(profile: RiskProfile, provider: CachingPriceProvider):
    config = get_config()
    portfolio = get_model_portfolio(profile, config)
    classes = get_asset_classes(config)
    end = date.today()
    start = end.replace(year=end.year - config.metrics.window_years)
    prices = {}
    for class_id in portfolio.allocations:
        try:
            prices[class_id] = provider.get_prices(classes[class_id].etf, start, end)
        except MarketDataUnavailable:
            continue
    metrics = compute_metrics(
        portfolio,
        prices,
        window_years=config.metrics.window_years,
        annualization_factor=config.metrics.annualization_factor,
    )
    return portfolio, metrics


def _portfolio_payload(profile: RiskProfile, portfolio: ModelPortfolio) -> schemas.PortfolioSchema:
    classes = get_asset_classes()
    items = []
    for class_id, weight in portfolio.allocations.items():
        ac = classes[class_id]
        items.append(
            schemas.AllocationItem(
                asset_class=class_id,
                etf_isin=ac.etf.isin,
                etf_name=ac.etf.name,
                weight_pct=weight,
            )
        )
    return schemas.PortfolioSchema(profile=profile, allocations=items, disclaimer=DISCLAIMER)


@router.get("/questionnaire", response_model=schemas.QuestionnaireSchema)
def get_questionnaire_endpoint() -> schemas.QuestionnaireSchema:
    questions = [
        schemas.QuestionSchema(
            id=q.id,
            dimension=q.dimension.value,
            text=q.text,
            options=[
                schemas.AnswerOptionSchema(id=o.id, label=o.label, score=o.score) for o in q.options
            ],
            required=q.required,
        )
        for q in get_questionnaire()
    ]
    return schemas.QuestionnaireSchema(disclaimer=DISCLAIMER, questions=questions)


@router.post("/profile", response_model=schemas.ProfileResultSchema)
def compute_profile_endpoint(
    body: schemas.QuestionnaireResponseSchema,
) -> schemas.ProfileResultSchema:
    config = get_config()
    try:
        score = compute_score(body.answers)
    except IncompleteQuestionnaire as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "incomplete_questionnaire", "message": str(exc)},
        ) from exc

    profile = score_to_profile(score, config.profiling.thresholds)
    portfolio = get_model_portfolio(profile, config)

    response_id = str(uuid.uuid4())
    trace_id = str(uuid.uuid4())
    trace = DecisionTrace(
        trace_id=trace_id,
        response_id=response_id,
        profile=profile,
        score=score,
        rule_version=RULE_VERSION,
        portfolio=portfolio,
    )

    conn = db.get_connection()
    try:
        db.save_profile(conn, response_id, body.answers, profile.value, score)
        db.save_trace(conn, trace)
    finally:
        conn.close()

    return schemas.ProfileResultSchema(
        profile=profile, score=score, trace_id=trace_id, disclaimer=DISCLAIMER
    )


@router.post("/portfolio", response_model=schemas.PortfolioSchema)
def get_portfolio_endpoint(body: schemas.ProfileRequest) -> schemas.PortfolioSchema:
    portfolio = get_model_portfolio(body.profile, get_config())
    return _portfolio_payload(body.profile, portfolio)


@router.post("/metrics", response_model=schemas.MetricsSchema)
def compute_metrics_endpoint(
    body: schemas.ProfileRequest,
    provider: CachingPriceProvider = Depends(get_price_provider),
) -> schemas.MetricsSchema:
    config = get_config()
    portfolio = get_model_portfolio(body.profile, config)
    classes = get_asset_classes(config)

    end = date.today()
    start = end.replace(year=end.year - config.metrics.window_years)

    prices = {}
    errors = 0
    for class_id in portfolio.allocations:
        etf = classes[class_id].etf
        try:
            prices[class_id] = provider.get_prices(etf, start, end)
        except MarketDataUnavailable:
            errors += 1

    if not prices:
        raise HTTPException(
            status_code=503,
            detail={"code": "market_data_unavailable", "message": "Sin datos de mercado"},
        )

    metrics = compute_metrics(
        portfolio,
        prices,
        window_years=config.metrics.window_years,
        annualization_factor=config.metrics.annualization_factor,
    )
    return schemas.MetricsSchema(
        profile=body.profile,
        expected_return_annual=metrics.expected_return_annual,
        volatility_annual=metrics.volatility_annual,
        max_drawdown=metrics.max_drawdown,
        correlations=metrics.correlations,
        window_years=metrics.window_years,
        as_of=metrics.as_of.isoformat(),
        warnings=metrics.warnings,
        disclaimer=DISCLAIMER,
    )


@router.post("/explanation", response_model=schemas.ExplanationSchema)
def generate_explanation_endpoint(
    body: schemas.ExplanationRequest,
    provider: CachingPriceProvider = Depends(get_price_provider),
    service: ExplanationService = Depends(get_explanation_service),
) -> schemas.ExplanationSchema:
    portfolio, metrics = _compute_metrics_for(body.profile, provider)
    explanation = service.explain(body.profile, portfolio, metrics, trace_id=body.trace_id)
    return schemas.ExplanationSchema(
        status=explanation.status,
        text_es=explanation.text_es,
        model=explanation.model,
        trace_id=explanation.trace_id,
        disclaimer=DISCLAIMER,
    )


@router.post("/rebalance", response_model=schemas.RebalanceAnalysisSchema)
def analyze_rebalance_endpoint(
    body: schemas.RebalanceRequest,
    service: ExplanationService = Depends(get_explanation_service),
) -> schemas.RebalanceAnalysisSchema:
    config = get_config()
    target_portfolio = get_model_portfolio(body.profile, config)
    current = {item.asset_class: item.weight_pct for item in body.current}
    threshold = (
        body.threshold_pp if body.threshold_pp is not None else config.rebalancing.threshold_pp
    )

    try:
        analysis = rebalancing.analyze(
            target_portfolio.allocations, current, threshold_pp=threshold
        )
    except rebalancing.InvalidComposition as exc:
        raise HTTPException(
            status_code=422,
            detail={"code": "invalid_composition", "message": str(exc)},
        ) from exc

    # FR-020a: el LLM SOLO redacta los movimientos ya calculados; degrada si falla.
    explanation_payload = None
    if analysis.needs_rebalance:
        current_portfolio = ModelPortfolio(profile=body.profile, allocations=current)
        explanation = service.explain_rebalance(
            body.profile, current_portfolio, target_portfolio, analysis.moves
        )
        explanation_payload = schemas.ExplanationSchema(
            status=explanation.status,
            text_es=explanation.text_es,
            model=explanation.model,
            trace_id=explanation.trace_id,
            disclaimer=DISCLAIMER,
        )

    return schemas.RebalanceAnalysisSchema(
        needs_rebalance=analysis.needs_rebalance,
        threshold_pp=analysis.threshold_pp,
        moves=[
            schemas.MoveItem(asset_class=m.asset_class, delta_pp=m.delta_pp) for m in analysis.moves
        ],
        explanation=explanation_payload,
        disclaimer=DISCLAIMER,
    )
