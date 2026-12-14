"""Геометрия последней позиции Qwen. Проекции нужны только для рисунка."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch

from llm_trace.labs.geometry import _words
from llm_trace.labs.geometry._steer import Intervention
from llm_trace.numerics import _projection
from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import array, integer, numbers

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer

angles = _projection.angles
project = _projection.project
tokenize = _words.tokenize

PATH, STEER, MATH = "path", "steer", "math"
PROMPT = "prompt"
MAX_STRENGTH = 50


@dataclass(frozen=True)
class _Candidates:
    norm: torch.Tensor
    scores: torch.Tensor
    probabilities: torch.Tensor

    def describe(self, tracer: Tracer, part: _words.Part) -> Payload:
        token = part["ids"][0]
        weight = tracer.model.lm_head.weight[token]
        logits = self.scores.select(1, token)
        higher = self.scores > logits.unsqueeze(1)
        ranks = higher.sum(-1) + 1
        return {
            **part,
            "length": length(weight).item(),
            "angles": array(angles(self.norm, weight)),
            "logits": array(logits),
            "probabilities": array(self.probabilities.select(1, token)),
            "ranks": numbers(ranks),
        }

    def report(self, tracer: Tracer, parts: list[_words.Part]) -> Payload:
        leaders = numbers(self.scores.argmax(-1))
        return {
            "normalized": array(length(self.norm, dim=-1)),
            "leaders": [tracer.token(token) for token in leaders],
            "candidates": [self.describe(tracer, part) for part in parts],
        }


def trajectory(tracer: Tracer, message: Message) -> Payload:
    """Отслеживает последнюю позицию фразы.

    Returns:
        Проекции состояний и прогнозы по кандидатам.
    """
    parts = tokenize(tracer, message)
    ids = tracer.encode(message.get(PROMPT))
    raw, scores, _ = tracer.read_states(ids)
    norm = tracer.model.model.norm(raw)
    return {
        PROMPT: message[PROMPT],
        **_projection.coordinates(raw),
        **_Candidates(norm, scores, scores.softmax(-1)).report(tracer, parts),
    }


def steer(tracer: Tracer, message: Message) -> Payload:
    """Сдвигает поток вдоль выбранного направления.

    Returns:
        Геометрия сдвига и изменение прогноза.
    """
    ids = tracer.encode(message.get(PROMPT))
    layer = integer(message.get("layer"), len(tracer.blocks), minimum=1)
    strength = integer(message.get("strength"), MAX_STRENGTH, minimum=-MAX_STRENGTH)
    part = tokenize(tracer, message)[0]
    shift = Intervention(layer, strength, part["ids"][0])
    return {
        PROMPT: message[PROMPT],
        "target": part,
        "layer": layer,
        "strength": strength,
        **shift.compare(tracer, ids),
    }


def arithmetic(tracer: Tracer, message: Message) -> Payload:
    """Вычисляет разность двух эмбеддингов и добавляет третий.

    Returns:
        Длины, углы и ближайшие токены.

    Raises:
        ValueError: У результата нет направления.
    """
    words = _words.Embeddings(tracer, tokenize(tracer, message, arithmetic=True))
    vectors = words.vectors()
    vector = vectors[0] - vectors[1] + vectors[2]
    magnitude = length(vector).item()
    if magnitude == 0:
        msg = "У нулевого результата нет направления."
        raise ValueError(msg)
    return {
        "parts": words.parts,
        "points": project(vectors)[0],
        "lengths": array(length(vectors, dim=-1)),
        "length": magnitude,
        "angles": array(angles(vectors.unsqueeze(1), vectors.unsqueeze(0))),
        "closest": words.closest(vector),
    }


@torch.inference_mode()
def geometry(tracer: Tracer, message: Message) -> Payload:
    """Запускает геометрический опыт.

    Returns:
        Название операции и измерения.

    Raises:
        ValueError: Неизвестный вид опыта.
    """
    operation = message.get("operation")
    if operation == PATH:
        measurements = trajectory(tracer, message)
    elif operation == STEER:
        measurements = steer(tracer, message)
    elif operation == MATH:
        measurements = arithmetic(tracer, message)
    else:
        msg = "Неизвестный геометрический опыт."
        raise ValueError(msg)
    return {"operation": operation, **measurements}
