"""Снятие остаточных состояний модели и контроль пропуском блока."""

from contextlib import ExitStack
from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch

from llm_trace.numerics._values import array, hidden_state

if TYPE_CHECKING:
    from collections.abc import Sequence

    from llm_trace.numerics._values import Inputs, Output
    from llm_trace.qwen._blocks import Block
    from llm_trace.qwen._model import Model
    from llm_trace.qwen._state import Prediction

ABSOLUTE_TOLERANCE = 0.0002
RELATIVE_TOLERANCE = 0.0001

type Weights = list[list[object]]
type States = tuple[torch.Tensor, torch.Tensor, tuple[torch.Tensor, ...] | None]


@dataclass(frozen=True, slots=True)
class _Skip:
    index: int

    def __call__(self, _module: object, inputs: Inputs, output: Output) -> None:
        original = inputs[0][self.index]
        hidden_state(output)[self.index].copy_(original)


@dataclass(slots=True)
class _Capture:
    states: list[torch.Tensor]

    def attach(self, stack: ExitStack, blocks: Sequence[Block]) -> None:
        for block in blocks:
            norm = block.post_attention_layernorm
            stack.enter_context(norm.register_forward_pre_hook(self.after_attention))
            stack.enter_context(block.register_forward_hook(self.after_block))

    def after_attention(self, _module: object, inputs: Inputs) -> None:
        state = inputs[0][0, -1]
        self.states.append(state.clone())

    def after_block(self, _module: object, _inputs: Inputs, output: Output) -> None:
        state = hidden_state(output)[0, -1]
        self.states.append(state.clone())


def _check_output(logits: torch.Tensor, expected: torch.Tensor) -> None:
    # На выходе линза должна воспроизводить обычный прогноз модели.
    torch.testing.assert_close(
        logits[-1], expected, atol=ABSOLUTE_TOLERANCE, rtol=RELATIVE_TOLERANCE
    )
    logits[-1] = expected


class Lens:
    def __init__(self, model: Model) -> None:
        self.model: Model = model
        self.blocks: Sequence[Block] = model.model.layers

    def read_states(self, ids: torch.Tensor, *, output_attentions: bool = False) -> States:
        inputs_embeds = self.model.model.embed_tokens(ids)
        capture = _Capture([inputs_embeds[0, -1]])
        prediction = self._forward(ids, capture, output_attentions=output_attentions)
        raw = torch.stack(capture.states)
        logits = self.model.lm_head(self.model.model.norm(raw))
        _check_output(logits, prediction.logits[0, -1])
        return raw, logits, prediction.attentions

    def measure(self, ids: torch.Tensor) -> tuple[torch.Tensor, Weights]:
        _, logits, attention = self.read_states(ids, output_attentions=True)
        if attention is None:
            error = "Модель не вернула веса внимания."
            raise RuntimeError(error)
        last_positions = (layer[0].select(1, -1) for layer in attention)
        weights = [array(position) for position in last_positions]
        return logits.softmax(-1), weights

    def skip_each(self, ids: torch.Tensor) -> torch.Tensor:
        return self.skipped_logits(ids).softmax(-1)

    def skipped_logits(self, ids: torch.Tensor) -> torch.Tensor:
        # Каждая строка пакета пропускает ровно свой блок, на всех позициях.
        with ExitStack() as stack:
            for index, block in enumerate(self.blocks):
                stack.enter_context(block.register_forward_hook(_Skip(index)))
            batch = ids.expand(len(self.blocks), -1)
            prediction = self.model(batch, use_cache=False, logits_to_keep=1)
            return prediction.logits.select(1, -1)

    def _forward(
        self, ids: torch.Tensor, capture: _Capture, *, output_attentions: bool
    ) -> Prediction:
        # Для линзы нужен единственный прогноз, но все промежуточные состояния.
        logits_to_keep = 1
        use_cache = False
        with ExitStack() as stack:
            capture.attach(stack, self.blocks)
            return self.model(
                ids,
                use_cache=use_cache,
                output_attentions=output_attentions,
                logits_to_keep=logits_to_keep,
            )
