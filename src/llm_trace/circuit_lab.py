"""Проверка различий между прогнозами и вклада отдельных компонентов Qwen."""

from typing import TYPE_CHECKING

import torch

from llm_trace.labs.circuits import _audit, _pair

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer


@torch.inference_mode()
def circuit_lab(tracer: Tracer, message: Message) -> Payload:
    """Выполняет независимый опыт, не меняя запись отладчика.

    Returns:
        Замеры двух фраз или результаты контролируемых вмешательств.

    Raises:
        ValueError: Неизвестная операция.
    """
    match message.get("operation"):
        case "pair":
            return _pair.compare(tracer, message)
        case "audit":
            return _audit.audit(tracer, message)
        case _:
            error = "Выберите сравнение фраз или проверку гипотезы."
            raise ValueError(error)
