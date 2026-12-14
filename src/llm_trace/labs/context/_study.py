"""Общие данные для сравнения контекстов и прогнозов."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, TypedDict

from llm_trace.numerics._values import integer, numbers

if TYPE_CHECKING:
    from collections.abc import Callable

    from torch import Tensor

    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer


class Prediction(TypedDict):
    leader: str
    leader_id: int
    confidence: float
    probability: float
    rank: float


@dataclass(frozen=True)
class Study:
    tracer: Tracer
    logits: Callable[[Tracer, Tensor], Tensor]

    def encode(self, text: object, limit: int) -> Tensor:
        ids = self.tracer.encode(text)
        if not 1 <= ids.size(1) <= limit:
            msg = f"Нужна фраза длиной от 1 до {limit} токенов."
            raise ValueError(msg)
        return ids

    def layer(self, message: Message) -> int:
        return integer(message.get("layer"), len(self.tracer.blocks), minimum=1)

    def compare(self, source: Tensor, base: Tensor) -> Payload:
        target = int(source.argmax().item())
        return {"source": self.predict(source, target), "base": self.predict(base, target)}

    def predict(self, probabilities: Tensor, target: int) -> Prediction:
        leader_id = int(probabilities.argmax().item())
        leader = self.tracer.token(leader_id)
        confidence = probabilities[leader_id].item()
        probability = probabilities[target]
        rank = 1 + (probabilities > probability).sum().item()
        return Prediction(
            leader=leader,
            leader_id=leader_id,
            confidence=confidence,
            probability=probability.item(),
            rank=rank,
        )


@dataclass(frozen=True)
class Contexts:
    study: Study
    left: Tensor
    right: Tensor

    def common_token(self) -> int:
        first = int(self.left[0, -1].item())
        second = int(self.right[0, -1].item())
        if first != second:
            tracer = self.study.tracer
            msg = (
                f"Последние токены различаются: {tracer.token(first)} (ID {first}) и "
                f"{tracer.token(second)} (ID {second}). Добавьте одинаковое окончание."
            )
            raise ValueError(msg)
        return first

    def describe(self, message: Message) -> Payload:
        tracer = self.study.tracer
        return {
            "a": message["a"],
            "b": message["b"],
            "tokens_a": [tracer.token(token) for token in numbers(self.left[0])],
            "tokens_b": [tracer.token(token) for token in numbers(self.right[0])],
        }
