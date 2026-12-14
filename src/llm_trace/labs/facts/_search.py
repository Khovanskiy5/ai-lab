"""Ключ последней позиции и сдвиг разрыва по линзе только на учебных фразах."""

from contextlib import ExitStack
from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch

from llm_trace.labs.facts._sample import GROUPS

if TYPE_CHECKING:
    from llm_trace.labs.facts._sample import Example
    from llm_trace.labs.facts._scores import Pair
    from llm_trace.numerics._values import Inputs


@dataclass(frozen=True)
class Search:
    keys: torch.Tensor
    shifts: torch.Tensor

    def strongest(self) -> int:
        return int(self.shifts.abs().argmax().item()) + 1


@dataclass(frozen=True)
class _Capture:
    keys: list[torch.Tensor]

    def __call__(self, _module: object, inputs: Inputs) -> None:
        last = inputs[0][0, -1]
        self.keys.append(last.clone())

    def aggregate(self, shifts: list[torch.Tensor]) -> Search:
        keys = torch.stack(self.keys)
        count = shifts[0].numel()
        matrix = keys.reshape(len(shifts), count, -1)
        return Search(matrix.mean(0), torch.stack(shifts).mean(0))


def _shift(pair: Pair, row: Example) -> torch.Tensor:
    _, scores, _ = pair.tracer.read_states(row.ids)
    gaps = pair.gap(scores)
    # Выход блока минус состояние после внимания того же блока.
    return gaps[2::2] - gaps[1::2]


def search(pair: Pair, sample: list[Example]) -> Search:
    capture = _Capture([])
    train = [row for row in sample if row.group == GROUPS[0]]
    with ExitStack() as stack:
        for block in pair.tracer.blocks:
            stack.enter_context(block.mlp.down_proj.register_forward_pre_hook(capture))
        shifts = [_shift(pair, row) for row in train]
    return capture.aggregate(shifts)
