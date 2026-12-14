"""Сдвиг последней позиции вдоль веса выбранного токена и оценка прогноза."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import torch
from torch.nn.functional import normalize

from llm_trace import trace_model
from llm_trace.numerics._projection import angles, project
from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import hidden_state, replace_state

if TYPE_CHECKING:
    from llm_trace.numerics._values import Inputs, Output, Payload


def _describe(tracer: trace_model.Tracer, ids: torch.Tensor, *, token: int) -> Payload:
    scores = trace_model.logits(tracer, ids)[0]
    return {
        "leader": tracer.token(int(scores.argmax().item())),
        "probability": scores.softmax(-1)[token].item(),
        "rank": (scores > scores[token]).sum().item() + 1,
        "logit": scores[token].item(),
    }


@dataclass(frozen=True)
class _Shift:
    direction: torch.Tensor
    strength: int
    details: Payload = field(default_factory=dict)

    def __call__(self, _module: object, _inputs: Inputs, output: Output) -> Output:
        hidden = hidden_state(output)
        modified = hidden.clone()
        before = hidden[0, -1]
        delta = self.direction * (self.strength / 100 * length(before))
        modified[0, -1] += delta
        self.measure(before, modified[0, -1], delta=delta)
        return replace_state(output, modified)

    def measure(self, before: torch.Tensor, after: torch.Tensor, *, delta: torch.Tensor) -> None:
        magnitude = length(before)
        vectors = torch.stack([before, after, self.direction * magnitude])
        turn = angles(before, after).item() if self.strength else float(0)
        self.details.update(
            length=magnitude.item(),
            change=length(delta).item(),
            turn=turn,
            points=project(vectors)[0],
        )


@dataclass(frozen=True)
class Intervention:
    layer: int
    strength: int
    token: int

    def compare(self, tracer: trace_model.Tracer, ids: torch.Tensor) -> Payload:
        direction = normalize(tracer.model.lm_head.weight[self.token], dim=0)
        shift = _Shift(direction, self.strength)
        base = _describe(tracer, ids, token=self.token)
        block = tracer.blocks[self.layer - 1]
        with block.register_forward_hook(shift):
            changed = _describe(tracer, ids, token=self.token)
        return {**shift.details, "before": base, "after": changed}
