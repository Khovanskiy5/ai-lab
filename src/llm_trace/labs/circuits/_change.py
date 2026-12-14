"""Одна строка пакета — одно вмешательство в последнюю позицию."""

from contextlib import ExitStack
from dataclasses import dataclass
from typing import TYPE_CHECKING

from llm_trace.trace_model import logits

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.labs.circuits._record import Record
    from llm_trace.numerics._values import Inputs


@dataclass(frozen=True)
class Change:
    row: int
    index: int
    donor: Tensor | None = None

    def apply(self, hidden: Tensor, width: int) -> None:
        start = self.index * width
        region = slice(start, start + width)
        replacement = 0 if self.donor is None else self.donor[region]
        hidden[self.row, -1, region] = replacement


@dataclass(frozen=True)
class _Hook:
    changes: list[Change]
    width: int

    def __call__(self, _module: object, inputs: Inputs) -> Inputs:
        modified = inputs[0].clone()
        for change in self.changes:
            change.apply(modified, self.width)
        return (modified,)


@dataclass(frozen=True)
class Trial:
    record: Record
    layer: int

    def attach(self, stack: ExitStack, *, heads: list[Change], neurons: list[Change]) -> None:
        block = self.record.tracer.blocks[self.layer - 1]
        attention = block.self_attn
        if heads:
            mask = _Hook(heads, attention.head_dim)
            stack.enter_context(attention.o_proj.register_forward_pre_hook(mask))
        if neurons:
            down = block.mlp.down_proj
            stack.enter_context(down.register_forward_pre_hook(_Hook(neurons, 1)))

    def run(self, size: int, *, heads: list[Change], neurons: list[Change]) -> Tensor:
        with ExitStack() as stack:
            self.attach(stack, heads=heads, neurons=neurons)
            return logits(self.record.tracer, self.record.ids.expand(size, -1))

    def transfer(self, donor: Record, *, head: int, neuron: int) -> Tensor:
        heads = donor.heads.entries[self.layer - 1]
        neurons = donor.neurons.entries[self.layer - 1]
        return self.run(
            3,
            heads=[Change(0, head, heads), Change(2, head, heads)],
            neurons=[Change(1, neuron, neurons), Change(2, neuron, neurons)],
        )
