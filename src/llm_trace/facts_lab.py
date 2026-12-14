"""Проверка ассоциаций и разбор ошибок локальной Qwen."""

from typing import TYPE_CHECKING

import torch

from llm_trace.labs.facts import _edit, _errors

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer


@torch.inference_mode()
def facts_lab(tracer: Tracer, message: Message) -> Payload:
    """Сравнивает независимые проходы исходной модели.

    Returns:
        Измерения до вмешательства, во время него и после снятия.

    Raises:
        ValueError: Неизвестная операция.
    """
    match message.get("operation"):
        case "edit":
            return _edit.experiment(tracer, message)
        case "errors":
            return _errors.diagnose(tracer, message)
        case _:
            error = "Выберите опыт с ассоциацией или разбор ошибки."
            raise ValueError(error)
