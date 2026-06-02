"""T015: contratos de los endpoints de US1 (FR-022 disclaimer, 422 incompleto)."""

from __future__ import annotations

COMPLETE_ANSWERS = {
    "answers": {
        "horizonte": "h3",
        "tolerancia": "t4",
        "objetivo": "o3",
        "experiencia": "e3",
    }
}


def test_questionnaire_returns_questions_and_disclaimer(client):
    resp = client.get("/questionnaire")
    assert resp.status_code == 200
    data = resp.json()
    assert data["disclaimer"]
    assert len(data["questions"]) == 4


def test_profile_endpoint_returns_profile_and_trace(client):
    resp = client.post("/profile", json=COMPLETE_ANSWERS)
    assert resp.status_code == 200
    data = resp.json()
    assert data["profile"] == "AGRESIVO"
    assert data["trace_id"]
    assert data["disclaimer"]


def test_profile_endpoint_is_deterministic(client):
    a = client.post("/profile", json=COMPLETE_ANSWERS).json()["profile"]
    b = client.post("/profile", json=COMPLETE_ANSWERS).json()["profile"]
    assert a == b


def test_incomplete_questionnaire_returns_422(client):
    resp = client.post("/profile", json={"answers": {"horizonte": "h1"}})
    assert resp.status_code == 422


def test_portfolio_endpoint_sums_100_and_has_disclaimer(client):
    resp = client.post("/portfolio", json={"profile": "MODERADO"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["disclaimer"]
    assert abs(sum(a["weight_pct"] for a in data["allocations"]) - 100.0) < 1e-6
