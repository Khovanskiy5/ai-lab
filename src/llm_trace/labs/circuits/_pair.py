"""Сравнение двух последовательностей в одной системе координат Qwen."""

from dataclasses import dataclass
from itertools import starmap
from typing import TYPE_CHECKING

import torch

from llm_trace.labs.circuits._change import Trial
from llm_trace.labs.circuits._record import Record, encode
from llm_trace.numerics._values import array, integer, numbers
from llm_trace.tensors import length

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer


LAYER = "layer"


def _units(left: torch.Tensor, right: torch.Tensor) -> list[Payload]:
    indices = numbers((left - right).abs().topk(8).indices)
    return [_unit(left, right, index=idx) for idx in indices]


def _unit(left: torch.Tensor, right: torch.Tensor, *, index: int) -> Payload:
    first = left[index].item()
    return {"index": index, "left": first, "right": right[index].item()}


def _distance(left: Record, right: Record) -> Payload:
    delta = left.states - right.states
    heads = left.tracer.model.config.num_attention_heads
    mixtures = torch.stack(left.heads.entries)
    mixtures -= torch.stack(right.heads.entries)
    shaped = mixtures.reshape(len(mixtures), heads, -1)
    pairs = zip(left.neurons.entries, right.neurons.entries, strict=True)
    return {
        "distances": array(length(delta, dim=-1)),
        "heads": array(length(shaped, dim=-1)),
        "units": list(starmap(_units, pairs)),
    }


@dataclass(frozen=True)
class _Pair:
    left: Record
    right: Record

    def transfer(self, message: Message) -> Payload:
        tracer = self.left.tracer
        config = tracer.model.config
        layer = integer(message.get(LAYER), len(tracer.blocks), minimum=1)
        head = integer(message.get("head"), config.num_attention_heads, minimum=1)
        neuron = integer(message.get("neuron"), config.intermediate_size - 1)
        return self._outcome(layer, head=head, neuron=neuron)

    def _outcome(self, layer: int, *, head: int, neuron: int) -> Payload:
        trial = Trial(self.right, layer)
        altered = trial.transfer(self.left, head=head - 1, neuron=neuron)
        scores = torch.cat((self.right.scores[-1:], altered))
        target = int(self.left.scores[-1].argmax().item())
        ids = numbers(scores.argmax(dim=-1))
        return {
            "layer": layer,
            "head": head,
            "neuron": neuron,
            "leaders": [self.left.tracer.token(idx) for idx in ids],
            "scores": array(scores.softmax(-1).select(1, target)),
        }


def compare(tracer: Tracer, message: Message) -> Payload:
    first = encode(tracer, message.get("a"))
    second = encode(tracer, message.get("b"))
    pair = _Pair(Record(tracer, first), Record(tracer, second))
    return {
        "operation": "pair",
        "a": message["a"],
        "b": message["b"],
        "left": pair.left.summary(),
        "right": pair.right.summary(),
        "transfer": pair.transfer(message) if LAYER in message else None,
        **_distance(pair.left, pair.right),
    }
