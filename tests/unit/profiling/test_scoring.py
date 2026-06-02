"""T012: casos límite del scoring de perfil (FR-002/FR-004, SC-001)."""

from __future__ import annotations

import pytest

from src.common.domain import RiskProfile
from src.profiling.scoring import compute_score, score_to_profile

THRESHOLDS = [6, 11, 16]


@pytest.mark.parametrize(
    "score,expected",
    [
        (4, RiskProfile.CONSERVADOR),
        (5, RiskProfile.CONSERVADOR),
        (6, RiskProfile.MODERADO),  # frontera → bucket superior
        (10, RiskProfile.MODERADO),
        (11, RiskProfile.DINAMICO),  # frontera → bucket superior
        (15, RiskProfile.DINAMICO),
        (16, RiskProfile.AGRESIVO),  # frontera → bucket superior
        (20, RiskProfile.AGRESIVO),
    ],
)
def test_score_boundaries_resolve_to_upper_bucket(score, expected):
    assert score_to_profile(score, THRESHOLDS) == expected


def test_thresholds_must_be_increasing():
    with pytest.raises(ValueError):
        score_to_profile(10, [11, 6, 16])


def test_thresholds_count():
    with pytest.raises(ValueError):
        score_to_profile(10, [6, 11])


def test_scoring_is_deterministic():
    answers = {"horizonte": "h3", "tolerancia": "t4", "objetivo": "o3", "experiencia": "e3"}
    runs = {compute_score(answers) for _ in range(5)}
    assert len(runs) == 1


def test_contradictory_answers_still_produce_a_profile():
    # Horizonte muy corto pero alta tolerancia: regla determinista igualmente.
    answers = {"horizonte": "h1", "tolerancia": "t4", "objetivo": "o1", "experiencia": "e1"}
    score = compute_score(answers)
    profile = score_to_profile(score, THRESHOLDS)
    assert profile in set(RiskProfile)


def test_unknown_question_ids_are_ignored():
    # Una respuesta a una pregunta inexistente no rompe ni suma score.
    answers = {
        "horizonte": "h1",
        "tolerancia": "t1",
        "objetivo": "o1",
        "experiencia": "e1",
        "pregunta_fantasma": "x9",
    }
    assert compute_score(answers) == 4  # 1+1+1+1, ignora la fantasma


def test_all_min_and_all_max():
    min_answers = {"horizonte": "h1", "tolerancia": "t1", "objetivo": "o1", "experiencia": "e1"}
    max_answers = {"horizonte": "h3", "tolerancia": "t4", "objetivo": "o3", "experiencia": "e3"}
    assert score_to_profile(compute_score(min_answers), THRESHOLDS) == RiskProfile.CONSERVADOR
    assert score_to_profile(compute_score(max_answers), THRESHOLDS) == RiskProfile.AGRESIVO
