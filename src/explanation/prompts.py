"""Plantillas de prompt para la capa de explicación.

REGLA CLAVE (Principio I, FR-015/FR-016): el prompt SOLO pide redactar a partir
de hechos ya calculados. Nunca pide al modelo decidir, elegir ni recalcular nada.
"""

from __future__ import annotations

from src.common.domain import ModelPortfolio, PortfolioMetrics, RebalanceMove, RiskProfile

_SYSTEM_RULES = (
    "Eres un asistente educativo. Redacta en español claro y sin jerga. "
    "NO tomas decisiones de inversión ni modificas las cifras: solo explicas los "
    "datos que se te proporcionan. No inventes activos, cifras ni factores que no "
    "estén en los datos. Recuerda al lector que esto es educativo y no asesoramiento."
)


def _format_allocations(portfolio: ModelPortfolio) -> str:
    return "; ".join(f"{k}: {v:.0f}%" for k, v in portfolio.allocations.items())


def build_portfolio_prompt(
    profile: RiskProfile, portfolio: ModelPortfolio, metrics: PortfolioMetrics
) -> str:
    return (
        f"{_SYSTEM_RULES}\n\n"
        f"Perfil de riesgo (ya calculado): {profile.value}\n"
        f"Asignación de la cartera (ya decidida): {_format_allocations(portfolio)}\n"
        f"Métricas (ya calculadas):\n"
        f"- Retorno esperado anualizado: {metrics.expected_return_annual:.2%}\n"
        f"- Volatilidad anualizada: {metrics.volatility_annual:.2%}\n"
        f"- Máximo drawdown histórico: {metrics.max_drawdown:.2%}\n\n"
        "Redacta una explicación breve (máx. 200 palabras) de por qué esta asignación "
        "encaja con el perfil y qué significa cada métrica para una persona sin "
        "conocimientos financieros. No cambies ninguna cifra."
    )


def build_rebalance_prompt(
    profile: RiskProfile,
    current_portfolio: ModelPortfolio,
    target_portfolio: ModelPortfolio,
    moves: list[RebalanceMove],
) -> str:
    moves_text = "; ".join(
        f"{m.asset_class}: {'+' if m.delta_pp >= 0 else ''}{m.delta_pp:.1f} p.p." for m in moves
    )
    return (
        f"{_SYSTEM_RULES}\n\n"
        f"Perfil de riesgo: {profile.value}\n"
        f"Asignación actual: {_format_allocations(current_portfolio)}\n"
        f"Asignación objetivo: {_format_allocations(target_portfolio)}\n"
        f"Movimientos de rebalanceo YA CALCULADOS por el sistema: {moves_text}\n\n"
        "Redacta una explicación breve de qué movimientos hay que hacer y por qué "
        "ayudan a volver a la asignación objetivo. No recalcules ni cambies los "
        "movimientos: solo descríbelos en lenguaje natural."
    )
