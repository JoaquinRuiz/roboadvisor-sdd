"""SC-009 / Principio V: una recomendación es reconstruible desde su traza."""

from __future__ import annotations

import json

import pytest

from src.common.domain import DecisionTrace, ModelPortfolio, RiskProfile
from src.persistence.db import get_connection, load_trace_row, save_trace


@pytest.fixture()
def conn():
    c = get_connection(":memory:")
    yield c
    c.close()


def test_trace_roundtrip_reconstructs_decision(conn):
    portfolio = ModelPortfolio(RiskProfile.MODERADO, {"RV_GLOBAL": 40.0, "RENTA_FIJA": 60.0})
    trace = DecisionTrace(
        trace_id="trace-1",
        response_id="resp-1",
        profile=RiskProfile.MODERADO,
        score=9,
        rule_version="scoring-v1",
        portfolio=portfolio,
    )
    save_trace(conn, trace)

    row = load_trace_row(conn, "trace-1")
    assert row is not None
    assert row["response_id"] == "resp-1"
    assert row["profile"] == "MODERADO"

    reconstructed = json.loads(row["portfolio_json"])
    assert reconstructed["profile"] == "MODERADO"
    assert reconstructed["allocations"] == portfolio.allocations


def test_unknown_trace_returns_none(conn):
    assert load_trace_row(conn, "does-not-exist") is None
