"""Detección de deriva y cálculo de movimientos de rebalanceo (FR-018..FR-020).

Determinista, sin LLM. Umbral = desviación absoluta en puntos porcentuales por
clase de activo (clarificación 2026-06-02). Solo informa; nunca ejecuta órdenes.
"""

from __future__ import annotations

from src.common.domain import RebalanceAnalysis, RebalanceMove

SUM_TOLERANCE = 1e-6


class InvalidComposition(ValueError):
    """La composición actual no suma 100% (FR-019a)."""


def analyze(
    target: dict[str, float],
    current: dict[str, float],
    threshold_pp: float = 5.0,
) -> RebalanceAnalysis:
    total = sum(current.values())
    if abs(total - 100.0) > SUM_TOLERANCE:
        raise InvalidComposition(f"Los pesos actuales suman {total}, deben sumar 100")

    classes = sorted(set(target) | set(current))
    moves: list[RebalanceMove] = []
    max_dev = 0.0
    for class_id in classes:
        t = target.get(class_id, 0.0)
        c = current.get(class_id, 0.0)
        delta = t - c
        moves.append(RebalanceMove(asset_class=class_id, delta_pp=delta))
        max_dev = max(max_dev, abs(delta))

    needs_rebalance = max_dev >= threshold_pp
    return RebalanceAnalysis(
        needs_rebalance=needs_rebalance,
        threshold_pp=threshold_pp,
        moves=moves,
    )
