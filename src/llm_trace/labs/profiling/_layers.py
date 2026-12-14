"""Время блоков, объём реальных тензоров и оценка плотных умножений."""

from contextlib import ExitStack
from dataclasses import dataclass, field
from statistics import median
from time import perf_counter
from typing import TYPE_CHECKING

from llm_trace.numerics._values import hidden_state

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.numerics._values import Inputs, Output, Payload
    from llm_trace.qwen._blocks import Block
    from llm_trace.trace_model import Tracer

PASSES = 3
MATRIX_DIMENSIONS = 2


@dataclass(slots=True)
class _Clock:
    samples: list[float] = field(default_factory=list)
    start: float = 0
    activation: int = 0

    def attach(self, stack: ExitStack, block: Block) -> None:
        stack.enter_context(block.register_forward_pre_hook(self.begin))
        stack.enter_context(block.register_forward_hook(self.end))

    def begin(self, _module: object, _inputs: Inputs) -> None:
        self.start = perf_counter()

    def end(self, _module: object, _inputs: Inputs, output: Output) -> None:
        elapsed = perf_counter() - self.start
        self.samples.append(elapsed * 1000)
        self.activation = hidden_state(output).nbytes


def _forward(tracer: Tracer, ids: Tensor) -> list[int]:
    cache = tracer.model(ids, use_cache=True, logits_to_keep=1).past_key_values
    if cache is None:
        error = "Qwen не вернула KV-кэш."
        raise RuntimeError(error)
    return [keys.nbytes + vectors.nbytes for keys, vectors, _ in cache]


def _passes(tracer: Tracer, ids: Tensor, *, clocks: list[_Clock]) -> list[int]:
    with ExitStack() as stack:
        for clock, block in zip(clocks, tracer.blocks, strict=True):
            clock.attach(stack, block)
        for _ in range(PASSES - 1):
            _forward(tracer, ids)
        return _forward(tracer, ids)


def _cost(tensors: dict[str, Tensor], index: int, *, tokens: int, width: int) -> Payload:
    # Матрицы блока — четыре проекции внимания и три проекции MLP.
    prefix = f"model.layers.{index}."
    weights = [weight for name, weight in tensors.items() if name.startswith(prefix)]
    matrices = sum(weight.numel() for weight in weights if weight.ndim == MATRIX_DIMENSIONS)
    return {
        "weight_bytes": sum(weight.nbytes for weight in weights),
        "flops": 2 * tokens * matrices + 4 * tokens**2 * width,
    }


def measure(tracer: Tracer, ids: Tensor) -> Payload:
    clocks = [_Clock() for _ in tracer.blocks]
    cache = _passes(tracer, ids, clocks=clocks)
    tensors = dict(tracer.model.named_parameters())
    return {
        "weight_bytes": sum(tensor.nbytes for tensor in tensors.values()),
        "layers": [
            {
                "ms": median(clock.samples),
                "activation_bytes": clock.activation,
                "kv_bytes": cache[index],
                **_cost(tensors, index, tokens=ids.numel(), width=tracer.model.config.hidden_size),
            }
            for index, clock in enumerate(clocks)
        ],
    }
