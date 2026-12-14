"""Поиск чувствительных узлов и контроль совместного эффекта на фиксированной паре."""

from dataclasses import dataclass
from itertools import starmap
from typing import TYPE_CHECKING

from llm_trace.labs.circuits._change import Change, Trial
from llm_trace.labs.circuits._contrast import contrast
from llm_trace.labs.circuits._record import Record, encode
from llm_trace.labs.circuits._recovery import Recovery
from llm_trace.numerics._values import integer, numbers

if TYPE_CHECKING:
    import torch

    from llm_trace.labs.circuits._contrast import Contrast
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer


def _indices(count: int) -> list[int]:
    return list(range(1, count + 1))


@dataclass(frozen=True)
class _Probe:
    goal: Contrast
    trial: Trial

    def run(self) -> Payload:
        record = self.goal.record
        tracer = record.tracer
        count = tracer.model.config.num_attention_heads
        activations = record.neurons.entries[self.trial.layer - 1]
        indices = numbers(activations.abs().topk(8).indices)
        return self._probe(count, indices)

    def _probe(self, count: int, indices: list[int]) -> Payload:
        masks = [Change(idx, idx) for idx in range(count)]
        rows = enumerate(indices, start=count)
        units = list(starmap(Change, rows))
        size = count + len(indices)
        scores = self.trial.run(size, heads=masks, neurons=units)
        return self._effects(scores[:count], scores[count:], indices=indices)

    def _effects(
        self, heads: torch.Tensor, neurons: torch.Tensor, *, indices: list[int]
    ) -> Payload:
        head = self.goal.strongest(heads)
        neuron = indices[self.goal.strongest(neurons)]
        return {
            "layer": self.trial.layer,
            "heads": self.goal.rows(heads, _indices(len(heads))),
            "neurons": self.goal.rows(neurons, indices),
            "head": head + 1,
            "neuron": neuron,
            **self._joint(head, neuron),
            **Recovery(self.goal, self.trial).run(head, neuron),
        }

    def _joint(self, head: int, neuron: int) -> Payload:
        record = self.goal.record
        donor = record.neurons.entries[self.trial.layer - 1]
        scores = self.trial.run(
            2,
            heads=[Change(0, head), Change(1, head)],
            neurons=[Change(0, neuron), Change(1, neuron, donor)],
        )
        joint = self.goal.describe(scores[0])
        return {"joint": joint, "restored": self.goal.describe(scores[1])}


def audit(tracer: Tracer, message: Message) -> Payload:
    record = Record(tracer, encode(tracer, message.get("a")))
    selected = integer(message.get("layer", 0), len(tracer.blocks))
    goal = contrast(record, message)
    skipped = tracer.skipped_logits(record.ids)
    layer = selected or goal.strongest(skipped) + 1
    return {
        "operation": "audit",
        "prompt": message["a"],
        "tokens": record.tokens(),
        "first": tracer.token(goal.first),
        "second": tracer.token(goal.second),
        "base": goal.describe(record.scores[-1]),
        "layers": goal.rows(skipped, _indices(len(skipped))),
        "automatic": not selected,
        **_Probe(goal, Trial(record, layer)).run(),
    }
