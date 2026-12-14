"""Проверка точности на входе и выходе o_proj из прогревочного прохода."""

from dataclasses import dataclass
from math import isfinite
from statistics import median
from time import perf_counter
from typing import TYPE_CHECKING, NamedTuple

from llm_trace.labs.profiling._kernels import BUILDERS

if TYPE_CHECKING:
    from torch import Tensor, nn

    from llm_trace.labs.profiling._kernels import Kernel
    from llm_trace.numerics._values import Inputs, Payload
    from llm_trace.trace_model import Tracer

REPEATS = 11
KERNEL_ERRORS = (RuntimeError, TypeError)


class Sample(NamedTuple):
    inputs: Tensor
    reference: Tensor


@dataclass(slots=True)
class _Capture:
    samples: list[Sample]

    def save(self, _module: object, inputs: Inputs, output: Tensor) -> None:
        states = inputs[0][0].clone()
        self.samples.append(Sample(states, output[0].clone()))


def warmup(tracer: Tracer, ids: Tensor, *, projection: nn.Linear) -> Sample:
    capture = _Capture([])
    with projection.register_forward_hook(capture.save):
        tracer.model(ids, use_cache=True, logits_to_keep=1)
    return capture.samples[0]


def _benchmark(kernel: Kernel, reference: Tensor) -> Payload:
    difference = (kernel.run().float() - reference).abs()
    maximum = float(difference.max().item())
    if not isfinite(maximum):
        return {"reason": "Нечисловой результат"}
    times: list[float] = []
    for _ in range(REPEATS):
        start = perf_counter()
        kernel.run()
        times.append((perf_counter() - start) * 1000)
    return {
        "ms": median(times),
        "weight_bytes": kernel.weight_bytes,
        "mae": difference.mean().item(),
        "max_error": maximum,
    }


def compare(sample: Sample, weight: Tensor) -> list[Payload]:
    rows: list[Payload] = []
    for name, prepare in BUILDERS:
        try:
            metrics = _benchmark(prepare(sample.inputs, weight), sample.reference)
        except KERNEL_ERRORS:
            metrics = {"reason": "Не удалось выполнить на CPU"}
        rows.append({"format": name, **metrics})
    return rows
