"""Одна и та же пара кандидатов до и после всех вмешательств."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from llm_trace.numerics._values import numbers

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.labs.circuits._record import Record
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer


def _candidate(tracer: Tracer, text: object, *, fallback: int) -> int:
    if isinstance(text, str) and not text:
        return fallback
    ids = tracer.encode(text)
    if ids.numel() != 1:
        tokens = numbers(ids[0])
        pieces = ", ".join(tracer.token(idx) for idx in tokens)
        msg = f"Нужен один токен, получены: {pieces}. Сравните только первые части."
        raise ValueError(msg)
    return int(ids.item())


@dataclass(frozen=True)
class Contrast:
    record: Record
    first: int
    second: int

    def __post_init__(self) -> None:
        if self.first == self.second:
            error = "Укажите два разных токена для сравнения."
            raise ValueError(error)

    def gap(self, scores: Tensor) -> Tensor:
        return scores[..., self.first] - scores[..., self.second]

    def strongest(self, scores: Tensor) -> int:
        baseline = self.gap(self.record.scores[-1])
        delta = self.gap(scores) - baseline
        return int(delta.abs().argmax().item())

    def describe(self, scores: Tensor) -> Payload:
        tracer = self.record.tracer
        probabilities = scores.softmax(-1)
        gap = self.gap(scores).item()
        return {
            "leader": tracer.token(int(scores.argmax().item())),
            "first": probabilities[self.first].item(),
            "second": probabilities[self.second].item(),
            "gap": gap,
            "delta": gap - self.gap(self.record.scores[-1]).item(),
        }

    def rows(self, scores: Tensor, indices: list[int]) -> list[Payload]:
        pairs = zip(indices, scores, strict=True)
        return [{"index": idx, **self.describe(row)} for idx, row in pairs]


def contrast(record: Record, message: Message) -> Contrast:
    top = numbers(record.scores[-1].topk(2).indices)
    candidate = message.get("first", "")
    first = _candidate(record.tracer, candidate, fallback=top[0])
    fallback = top[1] if first == top[0] else top[0]
    second = _candidate(record.tracer, message.get("second", ""), fallback=fallback)
    return Contrast(record, first, second)
