"""Сбор состояний последнего токена и проекция двух путей в общее пространство."""

from contextlib import ExitStack
from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch
from torch.nn.functional import normalize

from llm_trace.labs.context._neighborhood import layout
from llm_trace.numerics._projection import DIMENSIONS, angles, centered_fraction
from llm_trace.numerics._tensor_ops import decompose, length
from llm_trace.numerics._values import array, hidden_state

if TYPE_CHECKING:
    from llm_trace.labs.context._study import Contexts, Study
    from llm_trace.numerics._values import Inputs, Message, Output, Payload


@dataclass(frozen=True)
class _Trace:
    states: list[torch.Tensor]

    def capture(self, _module: object, _inputs: Inputs, output: Output) -> None:
        last = hidden_state(output)[0, -1]
        self.states.append(last.clone())

    @classmethod
    def collect(cls, study: Study, ids: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        embedding = study.tracer.model.model.embed_tokens(ids)[0, -1]
        trace = cls([embedding.clone()])
        # Не строим словарную проекцию для всех промежуточных состояний.
        with ExitStack() as stack:
            for block in study.tracer.blocks:
                stack.enter_context(block.register_forward_hook(trace.capture))
            probs = study.logits(study.tracer, ids)[0].softmax(-1)
        return torch.stack(trace.states), probs


@dataclass(frozen=True)
class _Paths:
    left: torch.Tensor
    right: torch.Tensor

    def projection(self) -> Payload:
        # Единичные векторы не дают последнему слою с большой нормой
        # определить весь масштаб рисунка.
        centered = normalize(torch.cat((self.left, self.right)).double())
        centered -= centered.mean(0)
        _, spectrum, axes = decompose(centered)
        space = centered @ axes[:DIMENSIONS].T
        shape = (2, len(self.left), DIMENSIONS)
        return {
            "fraction": centered_fraction(spectrum, 2),
            "steps": self.steps(space.reshape(shape)[..., :2]),
            "retained": centered_fraction(spectrum, DIMENSIONS),
            "pca": array(space.reshape(shape)),
            "umap": array(layout(centered, space).reshape(shape)),
            "distances": self.distances(),
        }

    def distances(self) -> list[object]:
        difference = self.left.double() - self.right.double()
        return array(length(difference, dim=-1))

    def identical(self, layer: int) -> bool:
        return torch.equal(self.left[layer], self.right[layer])

    def steps(self, points: torch.Tensor) -> list[Payload]:
        turns = array(angles(self.left, self.right))
        return [
            {
                "layer": layer,
                "a": array(points[0, layer]),
                "b": array(points[1, layer]),
                "angle": float(0) if self.identical(layer) else angle,
                "length_a": length(self.left[layer]).item(),
                "length_b": length(self.right[layer]).item(),
            }
            for layer, angle in enumerate(turns)
        ]


def path(pair: Contexts, message: Message) -> Payload:
    token = pair.common_token()
    left, source = _Trace.collect(pair.study, pair.left)
    right, base = _Trace.collect(pair.study, pair.right)
    return {
        **pair.describe(message),
        "token_id": token,
        "width": left.size(-1),
        **pair.study.compare(source, base),
        **_Paths(left, right).projection(),
    }
