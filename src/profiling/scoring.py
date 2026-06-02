"""Cálculo determinista del perfil de riesgo (FR-002, FR-003, FR-004).

Reglas:
- El score total es la suma de las puntuaciones de las opciones elegidas.
- Las fronteras son semiabiertas [a, b): el valor frontera cae en el bucket
  superior. Esto hace el caso límite determinista y documentado (FR-004).
"""

from __future__ import annotations

from src.common.domain import RiskProfile
from src.profiling.questionnaire import (
    Question,
    get_questionnaire,
    option_score,
    required_question_ids,
)

RULE_VERSION = "scoring-v1"

# Orden de perfiles de menor a mayor riesgo, alineado con los 3 umbrales.
_PROFILE_ORDER = [
    RiskProfile.CONSERVADOR,
    RiskProfile.MODERADO,
    RiskProfile.DINAMICO,
    RiskProfile.AGRESIVO,
]


class IncompleteQuestionnaire(ValueError):
    """Faltan respuestas obligatorias; no se calcula un perfil parcial (FR-003)."""

    def __init__(self, missing: set[str]):
        self.missing = missing
        super().__init__(f"Missing required answers: {sorted(missing)}")


def compute_score(answers: dict[str, str], questionnaire: list[Question] | None = None) -> int:
    questionnaire = questionnaire or get_questionnaire()
    required = required_question_ids()
    missing = required - set(answers)
    if missing:
        raise IncompleteQuestionnaire(missing)

    by_id = {q.id: q for q in questionnaire}
    total = 0
    for qid, option_id in answers.items():
        if qid not in by_id:
            continue
        total += option_score(by_id[qid], option_id)
    return total


def score_to_profile(score: int, thresholds: list[int]) -> RiskProfile:
    """Mapa score → perfil con fronteras semiabiertas [a, b).

    thresholds = [t1, t2, t3]:
      score < t1            -> CONSERVADOR
      t1 <= score < t2      -> MODERADO
      t2 <= score < t3      -> DINAMICO
      score >= t3           -> AGRESIVO
    """
    if len(thresholds) != 3:
        raise ValueError("Exactly 3 thresholds required for 4 profiles")
    t1, t2, t3 = thresholds
    if not (t1 < t2 < t3):
        raise ValueError("Thresholds must be strictly increasing")

    if score < t1:
        idx = 0
    elif score < t2:
        idx = 1
    elif score < t3:
        idx = 2
    else:
        idx = 3
    return _PROFILE_ORDER[idx]
