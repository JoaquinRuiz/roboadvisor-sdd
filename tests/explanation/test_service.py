"""T038: servicio de explicación con Ollama mockeado (FR-015/FR-017, SC-004)."""

from __future__ import annotations

from datetime import UTC, datetime

from src.common.domain import (
    ExplanationStatus,
    ModelPortfolio,
    PortfolioMetrics,
    RiskProfile,
)
from src.explanation.client import LLMTimeout, LLMUnavailable
from src.explanation.service import ExplanationService

PORTFOLIO = ModelPortfolio(RiskProfile.MODERADO, {"RV_GLOBAL": 40.0, "RENTA_FIJA": 60.0})
METRICS = PortfolioMetrics(
    expected_return_annual=0.05,
    volatility_annual=0.10,
    max_drawdown=-0.2,
    correlations={},
    window_years=10,
    as_of=datetime.now(UTC),
)


class _OkClient:
    def generate(self, prompt: str) -> str:
        # Devuelve el prompt para poder verificar que no se piden decisiones.
        return "Explicación generada en español."


class _TimeoutClient:
    def generate(self, prompt: str) -> str:
        raise LLMTimeout("slow")


class _UnavailableClient:
    def generate(self, prompt: str) -> str:
        raise LLMUnavailable("down")


def test_ok_path_returns_text():
    svc = ExplanationService(_OkClient(), model_name="test-model")
    result = svc.explain(RiskProfile.MODERADO, PORTFOLIO, METRICS, trace_id="t1")
    assert result.status == ExplanationStatus.OK
    assert result.text_es
    assert result.model == "test-model"
    assert result.trace_id == "t1"


def test_timeout_degrades_cleanly():
    svc = ExplanationService(_TimeoutClient())
    result = svc.explain(RiskProfile.MODERADO, PORTFOLIO, METRICS)
    assert result.status == ExplanationStatus.TIMEOUT
    assert result.text_es is None


def test_unavailable_degrades_cleanly():
    svc = ExplanationService(_UnavailableClient())
    result = svc.explain(RiskProfile.MODERADO, PORTFOLIO, METRICS)
    assert result.status == ExplanationStatus.UNAVAILABLE


def test_explanation_does_not_mutate_inputs():
    svc = ExplanationService(_OkClient())
    before_alloc = dict(PORTFOLIO.allocations)
    before_return = METRICS.expected_return_annual
    svc.explain(RiskProfile.MODERADO, PORTFOLIO, METRICS)
    assert PORTFOLIO.allocations == before_alloc
    assert METRICS.expected_return_annual == before_return


def test_prompt_never_asks_model_to_decide():
    captured = {}

    class _Capture:
        def generate(self, prompt: str) -> str:
            captured["prompt"] = prompt
            return "ok"

    svc = ExplanationService(_Capture())
    svc.explain(RiskProfile.MODERADO, PORTFOLIO, METRICS)
    prompt = captured["prompt"].lower()
    assert "no tomas decisiones" in prompt
    assert "ya calculad" in prompt or "ya decidid" in prompt
