"""Опыты с остаточным потоком локальной Qwen без обучения и генерации."""

from typing import TYPE_CHECKING

import torch

from llm_trace import trace_model
from llm_trace.labs.context import _patch
from llm_trace.labs.context._direction import direction
from llm_trace.labs.context._path import path
from llm_trace.labs.context._study import Contexts, Study

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload

logits = trace_model.logits
MAP_ROWS = _patch.MAP_ROWS
MAP_TOKENS = 12
PATH_TOKENS = 48
CONTEXT, DIRECTION, DETAIL, PATCH = "context", "direction", "detail", "patch"


def _compare(study: Study, message: Message, *, operation: str) -> Payload:
    limit = PATH_TOKENS if operation == CONTEXT else MAP_TOKENS
    left = study.encode(message.get("a"), limit)
    right = study.encode(message.get("b"), limit)
    pair = Contexts(study, left, right)
    if operation == CONTEXT:
        return path(pair, message)
    return _patch.patch(pair, message, detail=operation == DETAIL)


@torch.inference_mode()
def context_lab(tracer: trace_model.Tracer, message: Message) -> Payload:
    """Считает слои и позиции с единицы; слой 0 на пути — эмбеддинг.

    Returns:
        Прогнозы и измерения выбранного опыта.

    Raises:
        ValueError: Неизвестный вид опыта.
    """
    study = Study(tracer, logits)
    operation = message.get("operation")
    if operation == DIRECTION:
        measurements = direction(study, message)
    elif isinstance(operation, str) and operation in {CONTEXT, PATCH, DETAIL}:
        measurements = _compare(study, message, operation=operation)
    else:
        msg = "Неизвестный опыт с контекстом."
        raise ValueError(msg)
    return {"operation": operation, **measurements}
