"""Синхронные срезы перед проекциями внимания и MLP последней позиции."""

from contextlib import ExitStack
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from llm_trace.numerics._values import array, numbers

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.numerics._values import Inputs, Payload
    from llm_trace.trace_model import Tracer

LIMIT = 24


def encode(tracer: Tracer, prompt: object) -> Tensor:
    ids = tracer.encode(prompt)
    if ids.size(1) > LIMIT:
        msg = f"Для этого эксперимента сократите фразу до {LIMIT} токенов."
        raise ValueError(msg)
    return ids


@dataclass(slots=True)
class _Series:
    entries: list[Tensor] = field(default_factory=list)

    def __call__(self, _module: object, inputs: Inputs) -> None:
        state = inputs[0][0, -1]
        self.entries.append(state.clone())


@dataclass(slots=True)
class Record:
    tracer: Tracer
    ids: Tensor
    heads: _Series = field(default_factory=_Series)
    neurons: _Series = field(default_factory=_Series)
    states: Tensor = field(init=False)
    scores: Tensor = field(init=False)
    maps: tuple[Tensor, ...] = field(init=False)

    def __post_init__(self) -> None:
        with ExitStack() as stack:
            self._attach(stack)
            states, scores, maps = self.tracer.read_states(self.ids, output_attentions=True)
        if maps is None:
            msg = "Для сравнения нужны матрицы внимания."
            raise RuntimeError(msg)
        self.states = states
        self.scores = scores
        self.maps = maps

    def tokens(self) -> list[str]:
        return [self.tracer.token(index) for index in numbers(self.ids[0])]

    def summary(self) -> Payload:
        probabilities = self.scores.softmax(-1)
        peaks, ids = probabilities.max(dim=-1)
        return {
            "tokens": self.tokens(),
            "leaders": [self.tracer.token(index) for index in numbers(ids)],
            "probabilities": array(peaks),
            "maps": [array(layer[0]) for layer in self.maps],
        }

    def _attach(self, stack: ExitStack) -> None:
        for block in self.tracer.blocks:
            output = block.self_attn.o_proj
            down = block.mlp.down_proj
            stack.enter_context(output.register_forward_pre_hook(self.heads))
            stack.enter_context(down.register_forward_pre_hook(self.neurons))
