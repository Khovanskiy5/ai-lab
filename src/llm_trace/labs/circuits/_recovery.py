"""Восстановление отдельных выходов в проходе с занулённым эмбеддингом."""

from contextlib import ExitStack
from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch

from llm_trace.labs.circuits._change import Change

if TYPE_CHECKING:
    from llm_trace.labs.circuits._change import Trial
    from llm_trace.labs.circuits._contrast import Contrast
    from llm_trace.numerics._values import Payload


def _mask(embedded: torch.Tensor) -> torch.Tensor:
    size = embedded.size(1)
    batch = embedded.expand(size, -1, -1).clone()
    indices = torch.arange(size)
    batch[indices, indices] = 0
    return batch


@dataclass(frozen=True)
class Recovery:
    goal: Contrast
    trial: Trial

    def run(self, head: int, neuron: int) -> Payload:
        record = self.goal.record
        model = record.tracer.model
        batch = _mask(model.model.embed_tokens(record.ids))
        return self._test(batch, head=head, neuron=neuron)

    def _test(self, batch: torch.Tensor, *, head: int, neuron: int) -> Payload:
        scores = self._predict(batch)
        position = self.goal.strongest(scores)
        restored = self._restore(batch[position], head=head, neuron=neuron)
        indices = list(range(1, len(scores) + 1))
        return {
            "positions": self.goal.rows(scores, indices),
            "position": position + 1,
            "recovery": [self.goal.describe(row) for row in restored],
        }

    def _predict(self, batch: torch.Tensor) -> torch.Tensor:
        model = self.goal.record.tracer.model
        hidden = model.model(inputs_embeds=batch, use_cache=False).last_hidden_state
        return model.lm_head(hidden.select(1, -1))

    def _restore(self, masked: torch.Tensor, *, head: int, neuron: int) -> torch.Tensor:
        record = self.goal.record
        heads = record.heads.entries[self.trial.layer - 1]
        units = record.neurons.entries[self.trial.layer - 1]
        # Первая строка остаётся без подстановки для контроля пакетной погрешности.
        with ExitStack() as stack:
            self.trial.attach(
                stack,
                heads=[Change(1, head, heads), Change(3, head, heads)],
                neurons=[Change(2, neuron, units), Change(3, neuron, units)],
            )
            return self._predict(masked.expand(4, -1, -1))
