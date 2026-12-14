"""Параметры вмешательства и замена вклада одного нейрона или признака SAE."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from llm_trace.labs.features._dictionary import CODE_SIZE
from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import integer, is_number
from llm_trace.trace_model import logits

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.labs.features._dictionary import Features
    from llm_trace.labs.features._sample import Projection
    from llm_trace.numerics._values import Inputs, Message, Payload

NEURON, SAE, ATLAS = "neuron", "sae", "atlas"
LAST, ALL = "last", "all"
MAX_FACTOR = 4
DEFAULT_STEPS, MAX_STEPS = 32, 64
MAX_ACTIVE = 6


def _scope(message: Message) -> str:
    scope = message.get("scope", LAST)
    if not isinstance(scope, str) or scope not in {ALL, LAST}:
        msg = "Выберите все позиции или только последнюю."
        raise ValueError(msg)
    return scope


def _factor(message: Message) -> float:
    factor = message.get("factor", 0)
    if not is_number(factor) or not 0 <= factor <= MAX_FACTOR:
        msg = "Множитель должен быть от 0 до 4."
        raise ValueError(msg)
    return factor


def _index(message: Message, width: int) -> int | None:
    sae = message["operation"] in {SAE, ATLAS}
    index = message.get("feature" if sae else NEURON)
    if index is None:
        return None
    limit = CODE_SIZE if sae else width
    return integer(index, limit - 1)


@dataclass(frozen=True)
class _Edit:
    positions: slice
    index: int
    factor: float
    delta: Tensor

    def __call__(self, _module: object, args: Inputs) -> Inputs:
        modified = args[0].clone()
        if self.delta.ndim == 1:
            modified[0, self.positions, self.index] *= self.factor
        else:
            modified[0, self.positions] += self.delta
        return (modified,)


@dataclass(frozen=True)
class Options:
    scope: str
    factor: float
    index: int | None
    steps: int = 0
    top_k: int = 0

    @classmethod
    def parse(cls, message: Message, width: int) -> Options:
        scope = _scope(message)
        factor = _factor(message)
        index = _index(message, width)
        if message["operation"] in {SAE, ATLAS}:
            steps = integer(message.get("steps", DEFAULT_STEPS), MAX_STEPS, minimum=1)
            top_k = integer(message.get("k", 3), MAX_ACTIVE, minimum=1)
            return cls(scope, factor, index, steps, top_k)
        return cls(scope, factor, index)

    def apply(
        self, projection: Projection, ids: Tensor, *, features: Features
    ) -> tuple[Tensor, Payload]:
        index = features.select(self.index)
        edit = self._edit(features, index)
        with projection.module.register_forward_pre_hook(edit):
            altered = logits(projection.tracer, ids)[0]
        return altered, {
            **features.describe(index),
            "change_norm": length(edit.delta).item(),
        }

    def _edit(self, features: Features, index: int) -> _Edit:
        positions = slice(None)
        if self.scope == LAST:
            positions = slice(-1, None)
        change = features.activation[positions, index] * (self.factor - 1)
        # Меняем одно слагаемое декодера, сохраняя ошибку реконструкции.
        directions = features.directions
        delta = change
        if directions is not None:
            delta = change.unsqueeze(1) * directions[index]
        return _Edit(positions, index, self.factor, delta)
