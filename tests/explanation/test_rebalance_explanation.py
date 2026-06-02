"""T047: explain_rebalance redacta movimientos ya calculados (FR-020a)."""

from __future__ import annotations

from src.common.domain import ExplanationStatus, ModelPortfolio, RebalanceMove, RiskProfile
from src.explanation.client import LLMTimeout, LLMUnavailable
from src.explanation.service import ExplanationService

CURRENT = ModelPortfolio(RiskProfile.MODERADO, {"RV_GLOBAL": 50.0, "RENTA_FIJA": 50.0})
TARGET = ModelPortfolio(RiskProfile.MODERADO, {"RV_GLOBAL": 40.0, "RENTA_FIJA": 60.0})
MOVES = [
    RebalanceMove("RV_GLOBAL", -10.0),
    RebalanceMove("RENTA_FIJA", 10.0),
]


class _OkClient:
    def generate(self, prompt: str) -> str:
        return "Reduce renta variable y aumenta renta fija."


class _TimeoutClient:
    def generate(self, prompt: str) -> str:
        raise LLMTimeout("slow")


class _DownClient:
    def generate(self, prompt: str) -> str:
        raise LLMUnavailable("down")


def test_explain_rebalance_ok():
    svc = ExplanationService(_OkClient(), model_name="m")
    result = svc.explain_rebalance(RiskProfile.MODERADO, CURRENT, TARGET, MOVES, trace_id="t")
    assert result.status == ExplanationStatus.OK
    assert result.text_es


def test_explain_rebalance_timeout_degrades():
    svc = ExplanationService(_TimeoutClient())
    result = svc.explain_rebalance(RiskProfile.MODERADO, CURRENT, TARGET, MOVES)
    assert result.status == ExplanationStatus.TIMEOUT


def test_explain_rebalance_unavailable_degrades():
    svc = ExplanationService(_DownClient())
    result = svc.explain_rebalance(RiskProfile.MODERADO, CURRENT, TARGET, MOVES)
    assert result.status == ExplanationStatus.UNAVAILABLE


def test_explain_rebalance_does_not_alter_moves():
    svc = ExplanationService(_OkClient())
    before = [(m.asset_class, m.delta_pp) for m in MOVES]
    svc.explain_rebalance(RiskProfile.MODERADO, CURRENT, TARGET, MOVES)
    after = [(m.asset_class, m.delta_pp) for m in MOVES]
    assert before == after
