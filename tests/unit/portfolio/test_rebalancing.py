"""T045: lógica de rebalanceo y casos límite (FR-018/FR-019/FR-019a, SC-008)."""

from __future__ import annotations

import pytest

from src.portfolio.rebalancing import InvalidComposition, analyze

TARGET = {"RV_GLOBAL": 40.0, "RENTA_FIJA": 45.0, "RV_EMERGENTES": 10.0, "MAT_PRIMAS": 5.0}


def test_no_rebalance_when_below_threshold():
    current = {"RV_GLOBAL": 42.0, "RENTA_FIJA": 43.0, "RV_EMERGENTES": 10.0, "MAT_PRIMAS": 5.0}
    result = analyze(TARGET, current, threshold_pp=5.0)
    assert result.needs_rebalance is False


def test_rebalance_when_exactly_at_threshold():
    current = {"RV_GLOBAL": 45.0, "RENTA_FIJA": 40.0, "RV_EMERGENTES": 10.0, "MAT_PRIMAS": 5.0}
    result = analyze(TARGET, current, threshold_pp=5.0)  # desviación = 5.0 p.p.
    assert result.needs_rebalance is True


def test_rebalance_when_above_threshold():
    current = {"RV_GLOBAL": 50.0, "RENTA_FIJA": 35.0, "RV_EMERGENTES": 10.0, "MAT_PRIMAS": 5.0}
    result = analyze(TARGET, current, threshold_pp=5.0)
    assert result.needs_rebalance is True


def test_moves_net_to_zero():
    current = {"RV_GLOBAL": 50.0, "RENTA_FIJA": 35.0, "RV_EMERGENTES": 10.0, "MAT_PRIMAS": 5.0}
    result = analyze(TARGET, current)
    assert abs(sum(m.delta_pp for m in result.moves)) < 1e-9


def test_moves_direction():
    current = {"RV_GLOBAL": 50.0, "RENTA_FIJA": 35.0, "RV_EMERGENTES": 10.0, "MAT_PRIMAS": 5.0}
    result = analyze(TARGET, current)
    by_class = {m.asset_class: m.delta_pp for m in result.moves}
    assert by_class["RV_GLOBAL"] < 0  # hay que reducir
    assert by_class["RENTA_FIJA"] > 0  # hay que aumentar


def test_invalid_composition_rejected():
    current = {"RV_GLOBAL": 50.0, "RENTA_FIJA": 35.0}  # suma 85
    with pytest.raises(InvalidComposition):
        analyze(TARGET, current)


def test_just_below_threshold_boundary():
    current = {"RV_GLOBAL": 44.9, "RENTA_FIJA": 40.1, "RV_EMERGENTES": 10.0, "MAT_PRIMAS": 5.0}
    result = analyze(TARGET, current, threshold_pp=5.0)  # máx desv 4.9
    assert result.needs_rebalance is False
