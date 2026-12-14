"""Группы нейронов по сходству их откликов с профилями признаков SAE."""

from dataclasses import dataclass
from itertools import starmap
from typing import TYPE_CHECKING

from torch.nn import functional

from llm_trace.labs.features._verification import verify
from llm_trace.numerics._values import integer, numbers

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.labs.features._dictionary import Features
    from llm_trace.labs.features._sample import Projection
    from llm_trace.numerics._values import Message, Payload

EXAMPLES = 3


@dataclass(frozen=True)
class Atlas:
    scores: Tensor
    assignments: Tensor
    neuron: int | None

    @classmethod
    def build(cls, sample: Tensor, code: Tensor, *, neuron: object) -> Atlas:
        anchor = None
        if neuron is not None:
            anchor = integer(neuron, sample.size(1) - 1)
        # В обоих профилях одна координата соответствует одной реальной позиции.
        profiles = functional.normalize(sample, dim=0)
        scores = profiles.T @ functional.normalize(code, dim=0)
        peaks, indices = scores.abs().max(dim=1)
        return cls(scores, indices.masked_fill(peaks == 0, -1), anchor)

    def select(self, features: Features, index: int | None) -> int:
        if index is not None or self.neuron is None:
            return features.select(index)
        group = int(self.assignments[self.neuron].item())
        if group < 0:
            msg = "У этого нейрона нет ненулевого сходства с признаками на выборке."
            raise ValueError(msg)
        return group

    def describe(
        self, features: Features, index: int, *, projection: Projection, message: Message
    ) -> Payload:
        groups = list(starmap(self._group, enumerate(features.sample.T)))
        return {
            "atlas": {
                "neuron": self.neuron,
                "groups": groups,
                "unassigned": (self.assignments < 0).sum().item(),
            },
            "checks": verify(projection, message, index=index, encode=features.encode),
        }

    def _group(self, column: int, profile: Tensor) -> Payload:
        members = (self.assignments == column).nonzero().flatten()
        scores = self.scores.select(1, column)
        order = scores[members].abs().argsort(descending=True, stable=True)
        return {
            "index": column,
            "count": len(members),
            "anchor": None if self.neuron is None else scores[self.neuron].item(),
            "peak": profile.argmax().item() if profile.any() else None,
            "members": [
                {"index": neuron, "cosine": scores[neuron].item()}
                for neuron in numbers(members[order[:EXAMPLES]])
            ],
        }
