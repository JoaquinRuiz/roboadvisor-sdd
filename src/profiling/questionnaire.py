"""Definición del cuestionario de perfilado (FR-001).

Cubre las 4 dimensiones obligatorias: horizonte temporal, tolerancia a pérdidas,
objetivo de inversión y experiencia previa. Cada opción aporta un score entero.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Dimension(str, Enum):
    HORIZONTE = "HORIZONTE"
    TOLERANCIA_PERDIDAS = "TOLERANCIA_PERDIDAS"
    OBJETIVO = "OBJETIVO"
    EXPERIENCIA = "EXPERIENCIA"


@dataclass(frozen=True)
class AnswerOption:
    id: str
    label: str
    score: int


@dataclass(frozen=True)
class Question:
    id: str
    dimension: Dimension
    text: str
    options: list[AnswerOption]
    required: bool = True


QUESTIONNAIRE: list[Question] = [
    Question(
        id="horizonte",
        dimension=Dimension.HORIZONTE,
        text="¿Durante cuánto tiempo piensas mantener esta inversión?",
        options=[
            AnswerOption("h1", "Menos de 3 años", 1),
            AnswerOption("h2", "Entre 3 y 7 años", 3),
            AnswerOption("h3", "Más de 7 años", 5),
        ],
    ),
    Question(
        id="tolerancia",
        dimension=Dimension.TOLERANCIA_PERDIDAS,
        text="Si tu cartera cayera un 20% en un año, ¿qué harías?",
        options=[
            AnswerOption("t1", "Vendería todo para evitar más pérdidas", 1),
            AnswerOption("t2", "Vendería una parte", 2),
            AnswerOption("t3", "No haría nada y esperaría", 4),
            AnswerOption("t4", "Aprovecharía para invertir más", 5),
        ],
    ),
    Question(
        id="objetivo",
        dimension=Dimension.OBJETIVO,
        text="¿Cuál es tu objetivo principal con esta inversión?",
        options=[
            AnswerOption("o1", "Preservar el capital", 1),
            AnswerOption("o2", "Crecimiento moderado y estable", 3),
            AnswerOption("o3", "Maximizar el crecimiento a largo plazo", 5),
        ],
    ),
    Question(
        id="experiencia",
        dimension=Dimension.EXPERIENCIA,
        text="¿Qué experiencia previa tienes invirtiendo?",
        options=[
            AnswerOption("e1", "Ninguna", 1),
            AnswerOption("e2", "Algo de experiencia con fondos o depósitos", 3),
            AnswerOption("e3", "Experiencia amplia con distintos activos", 5),
        ],
    ),
]


def get_questionnaire() -> list[Question]:
    return QUESTIONNAIRE


def required_question_ids() -> set[str]:
    return {q.id for q in QUESTIONNAIRE if q.required}


def option_score(question: Question, option_id: str) -> int:
    for opt in question.options:
        if opt.id == option_id:
            return opt.score
    raise KeyError(f"Unknown option '{option_id}' for question '{question.id}'")
