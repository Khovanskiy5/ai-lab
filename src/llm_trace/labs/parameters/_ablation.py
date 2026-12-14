"""Прямой проход и сравнение прогнозов при отключении слоёв и голов."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from llm_trace import trace_model

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.numerics._values import Inputs, Payload
    from llm_trace.qwen._blocks import Block


@dataclass(frozen=True)
class _HeadMask:
    heads: int

    def __call__(self, _module: object, inputs: Inputs) -> Inputs:
        output = inputs[0].clone()
        width = output.size(-1) // self.heads
        for index in range(self.heads):
            start = index * width
            output[index, ..., start : start + width] = 0
        return (output,)


def _removed(tracer: trace_model.Tracer, ids: Tensor, *, block: Block) -> Tensor:
    heads = tracer.model.config.num_attention_heads
    with block.self_attn.o_proj.register_forward_pre_hook(_HeadMask(heads)):
        batch = ids.expand(heads, -1)
        return trace_model.logits(tracer, batch).softmax(-1)


def _evaluate(tracer: trace_model.Tracer, rows: Tensor, *, target: int) -> list[Payload]:
    return [
        {
            "index": index,
            "score": row[target].item(),
            "leader": tracer.token(int(row.argmax().item())),
        }
        for index, row in enumerate(rows, start=1)
    ]


def ablate(tracer: trace_model.Tracer, ids: Tensor, *, block: Block) -> Payload:
    """По очереди отключает слои и головы.

    Returns:
        Вероятности исходного лидера и новые лидеры.
    """
    base = trace_model.logits(tracer, ids)[0].softmax(-1)
    target = int(base.argmax().item())
    layers = tracer.skip_each(ids)
    removed = _removed(tracer, ids, block=block)
    return {
        "target": tracer.token(target),
        "before": base[target].item(),
        "layers": _evaluate(tracer, layers, target=target),
        "heads": _evaluate(tracer, removed, target=target),
    }
