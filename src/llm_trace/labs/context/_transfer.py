"""Пакет переносов: донор, контроль и по одной замене на каждую следующую строку."""

from contextlib import ExitStack
from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch

from llm_trace.numerics._values import hidden_state, replace_state

if TYPE_CHECKING:
    from llm_trace.labs.context._study import Contexts, Prediction
    from llm_trace.numerics._values import Inputs, Output
    from llm_trace.qwen._blocks import Block

BLOCK_ROW, MLP_ROW, ATTENTION_ROW, FIRST_HEAD = 2, 3, 4, 5


@dataclass(frozen=True)
class _Transfer:
    offset: int
    position: int | None
    heads: int

    def register(self, stack: ExitStack, block: Block) -> None:
        stack.enter_context(block.register_forward_hook(self.block))
        if self.position is not None:
            stack.enter_context(block.mlp.register_forward_hook(self.mlp))
            projection = block.self_attn.o_proj
            stack.enter_context(projection.register_forward_pre_hook(self.attention))

    def block(self, _module: object, _inputs: Inputs, output: Output) -> Output:
        states = hidden_state(output)
        donor = states[0]
        hidden = states.clone()
        if self.position is None:
            columns = torch.arange(len(donor), device=hidden.device)
            hidden[BLOCK_ROW + self.offset + columns, columns] = donor
        else:
            hidden[BLOCK_ROW, self.position] = donor[self.position]
        return replace_state(output, hidden)

    def mlp(self, _module: object, _inputs: Inputs, output: torch.Tensor) -> torch.Tensor:
        changed = output.clone()
        changed[MLP_ROW, self.position] = output[0, self.position]
        return changed

    def attention(self, _module: object, inputs: Inputs) -> Inputs:
        # До o_proj результаты голов ещё лежат рядом, без смешивания.
        changed = inputs[0].clone()
        donor = inputs[0][0, self.position]
        changed[ATTENTION_ROW, self.position] = donor
        width = changed.size(-1) // self.heads
        for index in range(self.heads):
            span = slice(index * width, (index + 1) * width)
            changed[FIRST_HEAD + index, self.position, span] = donor[span]
        return (changed, *inputs[1:])


def _inputs(pair: Contexts, layers: tuple[int, ...], *, position: int | None) -> torch.Tensor:
    if position is None:
        rows = BLOCK_ROW + pair.right.size(1) * len(layers)
    else:
        tracer = pair.study.tracer
        rows = FIRST_HEAD + tracer.model.config.num_attention_heads
    controls = pair.right.expand(rows - 1, -1)
    return torch.cat((pair.left, controls))


def _register(
    stack: ExitStack, pair: Contexts, *, layers: tuple[int, ...], position: int | None
) -> None:
    tracer = pair.study.tracer
    heads = tracer.model.config.num_attention_heads
    for index, layer in enumerate(layers):
        transfer = _Transfer(index * pair.right.size(1), position, heads)
        transfer.register(stack, tracer.blocks[layer - 1])


def batch(
    pair: Contexts, layers: tuple[int, ...], *, position: int | None = None
) -> list[Prediction]:
    inputs = _inputs(pair, layers, position=position)
    with ExitStack() as stack:
        _register(stack, pair, layers=layers, position=position)
        probs = pair.study.logits(pair.study.tracer, inputs).softmax(-1)
    target = int(probs[0].argmax().item())
    return [pair.study.predict(row, target) for row in probs]
