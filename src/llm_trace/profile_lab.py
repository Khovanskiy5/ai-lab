"""Отдельный замер ресурсов Qwen на CPU."""

from typing import TYPE_CHECKING

import torch

from llm_trace.labs.profiling import _layers, _precision
from llm_trace.numerics._values import integer

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer


@torch.inference_mode()
def profile_lab(tracer: Tracer, message: Message) -> Payload:
    """Профилирует обработку фразы и одну выходную проекцию внимания.

    Returns:
        Замеры блоков, оценка операций и сравнение доступных форматов.
    """
    ids = tracer.encode(message.get("prompt"))
    blocks = tracer.blocks
    layer = integer(message.get("layer", 1), len(blocks), minimum=1)
    projection = blocks[layer - 1].self_attn.o_proj
    sample = _precision.warmup(tracer, ids, projection=projection)
    return {
        "prompt": message["prompt"],
        "tokens": ids.numel(),
        "threads": torch.get_num_threads(),
        "layer": layer,
        "passes": _layers.PASSES,
        "repeats": _precision.REPEATS,
        **_layers.measure(tracer, ids),
        "formats": _precision.compare(sample, projection.weight),
    }
