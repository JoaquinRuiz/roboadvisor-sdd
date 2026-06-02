"""Servicio de explicación: aísla el LLM tras una interfaz (Principio I).

Recibe decisiones YA TOMADAS y devuelve texto. Nunca decide ni recalcula. Degrada
limpiamente si el modelo no está disponible (FR-017).
"""

from __future__ import annotations

from src.common.domain import (
    Explanation,
    ExplanationStatus,
    ModelPortfolio,
    PortfolioMetrics,
    RebalanceMove,
    RiskProfile,
)
from src.explanation.client import LLMClient, LLMTimeout, LLMUnavailable
from src.explanation.prompts import build_portfolio_prompt, build_rebalance_prompt


class ExplanationService:
    def __init__(self, client: LLMClient, model_name: str | None = None):
        self.client = client
        self.model_name = model_name

    def _run(self, prompt: str, trace_id: str | None) -> Explanation:
        try:
            text = self.client.generate(prompt)
        except LLMTimeout:
            return Explanation(status=ExplanationStatus.TIMEOUT, trace_id=trace_id)
        except (LLMUnavailable, Exception):  # noqa: BLE001 — degradación limpia garantizada
            return Explanation(status=ExplanationStatus.UNAVAILABLE, trace_id=trace_id)
        return Explanation(
            status=ExplanationStatus.OK,
            text_es=text,
            model=self.model_name,
            trace_id=trace_id,
        )

    def explain(
        self,
        profile: RiskProfile,
        portfolio: ModelPortfolio,
        metrics: PortfolioMetrics,
        trace_id: str | None = None,
    ) -> Explanation:
        prompt = build_portfolio_prompt(profile, portfolio, metrics)
        return self._run(prompt, trace_id)

    def explain_rebalance(
        self,
        profile: RiskProfile,
        current_portfolio: ModelPortfolio,
        target_portfolio: ModelPortfolio,
        moves: list[RebalanceMove],
        trace_id: str | None = None,
    ) -> Explanation:
        """FR-020a: redacta los movimientos YA calculados; nunca los recalcula."""
        prompt = build_rebalance_prompt(profile, current_portfolio, target_portfolio, moves)
        return self._run(prompt, trace_id)
