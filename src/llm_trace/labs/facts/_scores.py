"""Сопоставление одной пары с полным словарём на всех этапах опыта."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from llm_trace.numerics._values import numbers

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer


def _token(tracer: Tracer, candidate: object) -> int:
    ids = tracer.encode(candidate)
    if ids.numel() != 1:
        indices = numbers(ids[0])
        parts = ", ".join(tracer.token(idx) for idx in indices)
        error = f"Нужен один токен с учётом пробела. Получены: {parts}."
        raise ValueError(error)
    return int(ids.item())


@dataclass(frozen=True)
class Pair:
    tracer: Tracer
    first: int
    second: int

    def __post_init__(self) -> None:
        if self.first == self.second:
            error = "Для сравнения нужны разные токены."
            raise ValueError(error)

    def labels(self) -> Payload:
        token = self.tracer.token
        return {"first": token(self.first), "second": token(self.second)}

    def gap(self, scores: Tensor) -> Tensor:
        return scores[..., self.first] - scores[..., self.second]

    def describe(self, scores: Tensor) -> Payload:
        logs = scores.double().log_softmax(-1)
        probabilities = logs.exp()
        return {
            "leader": self.tracer.token(int(scores.argmax().item())),
            "firstRank": 1 + (scores > scores[self.first]).sum().item(),
            "secondRank": 1 + (scores > scores[self.second]).sum().item(),
            "firstProbability": probabilities[self.first].item(),
            "secondProbability": probabilities[self.second].item(),
            "gap": self.gap(scores).item(),
            "entropy": -(probabilities * logs).sum().item(),
        }

    def trial(self, base: Tensor, changed: Tensor, *, restored: Tensor) -> Payload:
        probabilities = base.double().softmax(-1)
        changed_probs = changed.double().softmax(-1)
        distance = (probabilities - changed_probs).abs().sum()
        return {
            "before": self.describe(base),
            "after": self.describe(changed),
            "distance": distance.item() / 2,
            "rollback": (base - restored).abs().max().item(),
        }


def neutral(message: Message) -> bool:
    fields = message.get("first", ""), message.get("second", "")
    return fields == ("", "")


def candidates(tracer: Tracer, message: Message) -> Pair:
    first = _token(tracer, message.get("first"))
    return Pair(tracer, first, _token(tracer, message.get("second")))
