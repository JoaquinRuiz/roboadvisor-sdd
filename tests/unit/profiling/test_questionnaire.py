"""T013: cuestionario incompleto → sin perfil (FR-003)."""

from __future__ import annotations

import pytest

from src.profiling.questionnaire import (
    Dimension,
    get_questionnaire,
    option_score,
    required_question_ids,
)
from src.profiling.scoring import IncompleteQuestionnaire, compute_score


def test_questionnaire_covers_four_required_dimensions():
    dims = {q.dimension for q in get_questionnaire()}
    assert dims == set(Dimension)


def test_incomplete_questionnaire_raises():
    answers = {"horizonte": "h1"}  # faltan 3 dimensiones
    with pytest.raises(IncompleteQuestionnaire) as exc:
        compute_score(answers)
    assert "tolerancia" in exc.value.missing


def test_unknown_option_raises_keyerror():
    q = get_questionnaire()[0]
    with pytest.raises(KeyError):
        option_score(q, "nonexistent-option")


def test_complete_questionnaire_does_not_raise():
    answers = dict.fromkeys(required_question_ids(), None)
    # asigna una opción válida por pregunta
    answers = {
        "horizonte": "h2",
        "tolerancia": "t3",
        "objetivo": "o2",
        "experiencia": "e2",
    }
    assert compute_score(answers) > 0
