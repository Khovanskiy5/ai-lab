"""Сигналы SwiGLU и слагаемое нейрона в выходе MLP на последней позиции."""

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import torch
from torch.nn import functional

from llm_trace.labs.features._verification import verify
from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import array, numbers

if TYPE_CHECKING:
    from collections.abc import Generator

    from llm_trace.labs.features._dictionary import Features
    from llm_trace.labs.features._sample import Projection
    from llm_trace.numerics._values import Inputs, Message, Payload


def _branch(module: object, name: str) -> torch.nn.Linear:
    if isinstance(module, torch.nn.Module):
        child = module.get_submodule(name)
        if isinstance(child, torch.nn.Linear):
            return child
    msg = "Для микроскопа нужны обе входные проекции MLP."
    raise TypeError(msg)


def _similar(sample: torch.Tensor, index: int) -> list[Payload]:
    # Сходство профилей активаций по всем позициям выборки, не сходство весов.
    norms = length(sample, dim=0)
    if not norms[index].item():
        return []
    profiles = functional.normalize(sample, dim=0)
    scores = profiles.T @ profiles.select(1, index)
    norms[index] = 0
    count = min(5, len(scores))
    scores.masked_fill_(norms == 0, -torch.inf)
    indices = scores.topk(count).indices
    return [
        {"index": other, "cosine": scores[other].item()}
        for other in numbers(indices)
        if norms[other].item()
    ]


@dataclass(frozen=True)
class _Signal:
    inputs: list[torch.Tensor] = field(default_factory=list)
    outputs: list[torch.Tensor] = field(default_factory=list)

    def __call__(self, _module: object, args: Inputs, output: torch.Tensor) -> None:
        source = args[0]
        self.inputs.append(source[0, -1].clone())
        self.outputs.append(output[0, -1].clone())


@dataclass(frozen=True)
class Microscope:
    projection: Projection
    gate: _Signal = field(default_factory=_Signal)
    up: _Signal = field(default_factory=_Signal)
    down: _Signal = field(default_factory=_Signal)

    @contextmanager
    def observe(self, steps: int) -> Generator[None]:
        if steps:
            yield
            return
        with (
            self._branch("gate_proj").register_forward_hook(self.gate),
            self._branch("up_proj").register_forward_hook(self.up),
            self.projection.module.register_forward_hook(self.down),
        ):
            yield

    def describe(self, features: Features, selected: int | None, *, message: Message) -> Payload:
        index = features.select(selected)
        return {
            "microscope": self._details(features.sample, index),
            "checks": verify(self.projection, message, index=index),
        }

    def _branch(self, name: str) -> torch.nn.Linear:
        block = self.projection.tracer.blocks[self.projection.layer - 1]
        return _branch(block.mlp, name)

    def _details(self, sample: torch.Tensor, index: int) -> Payload:
        gate = self._branch("gate_proj").weight[index]
        up = self._branch("up_proj").weight[index]
        outgoing = self.projection.module.weight.select(1, index)
        return {
            "source": array(self.gate.inputs[0]),
            "gate_weights": array(gate),
            "up_weights": array(up),
            "outgoing": array(outgoing),
            "original": self._reading(0, index=index, outgoing=outgoing),
            "altered": self._reading(1, index=index, outgoing=outgoing),
            "similar": _similar(sample, index),
        }

    def _reading(self, turn: int, *, index: int, outgoing: torch.Tensor) -> Payload:
        gate = self.gate.outputs[turn][index]
        up = self.up.outputs[turn][index]
        activation = self.down.inputs[turn][index]
        term = outgoing * activation
        return {
            "gate": gate.item(),
            "silu": functional.silu(gate).item(),
            "up": up.item(),
            "activation": activation.item(),
            "term": array(term),
            "norm": length(term).item(),
            "output": array(self.down.outputs[turn]),
        }
