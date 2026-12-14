"""Временное обновление выходной проекции MLP ранга один."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from llm_trace import trace_model
from llm_trace.labs.facts._sample import examples
from llm_trace.labs.facts._scores import candidates
from llm_trace.labs.facts._search import search
from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import array, integer

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.labs.facts._sample import Example
    from llm_trace.labs.facts._scores import Pair
    from llm_trace.numerics._values import Inputs, Message, Payload

PER_MILLE = 1000
MAX_STRENGTH = 10


@dataclass(frozen=True)
class Update:
    key: Tensor
    direction: Tensor

    def __call__(self, _module: object, inputs: Inputs, output: Tensor) -> Tensor:
        # (W + v kᵀ)x = Wx + (kᵀx)v на всех позициях. Параметр модели не меняется.
        responses = inputs[0] @ self.key
        return output + responses.unsqueeze(-1) * self.direction

    def norm(self) -> float:
        return (length(self.key) * length(self.direction)).item()


def _update(pair: Pair, key: Tensor, *, layer: int, strength: int) -> Update:
    block = pair.tracer.blocks[layer - 1]
    head = pair.tracer.model.lm_head.weight
    direction = head[pair.first] - head[pair.second]
    scale = length(block.mlp.down_proj.weight) * (strength / PER_MILLE)
    if not length(key).item() or not length(direction).item():
        error = "Нулевой ключ или направление. Измените слой или кандидатов."
        raise ValueError(error)
    direction /= length(direction)
    return Update(key / length(key), direction * scale)


def _measure(pair: Pair, row: Example, *, layer: int, update: Update) -> Payload:
    block = pair.tracer.blocks[layer - 1]
    base = trace_model.logits(pair.tracer, row.ids)[0]
    with block.mlp.down_proj.register_forward_hook(update):
        changed = trace_model.logits(pair.tracer, row.ids)[0]
    restored = trace_model.logits(pair.tracer, row.ids)[0]
    return {
        "group": row.group,
        "prompt": row.prompt,
        **pair.trial(base, changed, restored=restored),
    }


def _run(pair: Pair, sample: list[Example], *, selected: int, strength: int) -> Payload:
    found = search(pair, sample)
    layer = selected or found.strongest()
    key = found.keys[layer - 1]
    update = _update(pair, key, layer=layer, strength=strength)
    return {
        "operation": "edit",
        **pair.labels(),
        "layer": layer,
        "shifts": array(found.shifts),
        "strength": strength,
        "norm": update.norm(),
        "rows": [_measure(pair, row, layer=layer, update=update) for row in sample],
    }


def experiment(tracer: trace_model.Tracer, message: Message) -> Payload:
    pair = candidates(tracer, message)
    selected = integer(message.get("layer", 0), len(tracer.blocks))
    strength = integer(message.get("strength", 5), MAX_STRENGTH)
    return _run(pair, examples(tracer, message), selected=selected, strength=strength)
