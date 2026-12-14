"""Подготовка аргументов реальных CPU-операторов вне интервала замера."""

from functools import partial
from typing import TYPE_CHECKING, NamedTuple

import torch

from llm_trace.labs.profiling._operators import resolve

if TYPE_CHECKING:
    from collections.abc import Callable

GROUP = 32
INT8_LIMIT = 127
INT4_LIMIT = 7
MIN_SCALE = 1e-12


class Kernel(NamedTuple):
    run: Callable[[], torch.Tensor]
    weight_bytes: int


def _floating(inputs: torch.Tensor, weight: torch.Tensor, *, dtype: torch.dtype) -> Kernel:
    matrix = weight.to(dtype).t()
    return Kernel(partial(torch.mm, inputs.to(dtype), matrix), matrix.nbytes)


def _int8(inputs: torch.Tensor, weight: torch.Tensor) -> Kernel:
    scales = (weight.abs().amax(dim=1) / INT8_LIMIT).clamp_min(MIN_SCALE)
    codes = (weight / scales.unsqueeze(1)).round().to(torch.int8)
    operator = resolve("_weight_int8pack_mm")
    return Kernel(partial(operator, inputs, codes, scales), codes.nbytes + scales.nbytes)


def _pack(weight: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    groups = weight.view(weight.size(0), -1, GROUP)
    scales = (groups.abs().amax(dim=2) / INT4_LIMIT).clamp_min(MIN_SCALE)
    # Оператор читает (код − 8) × масштаб + смещение для каждой группы.
    signed = (groups / scales.unsqueeze(2)).round()
    codes = signed.add(8).to(torch.int32).view_as(weight)
    pack = resolve("_convert_weight_to_int4pack_for_cpu")
    return pack(codes, 2), scales.t()


def _int4(inputs: torch.Tensor, weight: torch.Tensor) -> Kernel:
    packed, scales = _pack(weight)
    metadata = torch.stack((scales, torch.zeros_like(scales)), dim=-1)
    operator = resolve("_weight_int4pack_mm_for_cpu")
    run = partial(operator, inputs, packed, GROUP, metadata)
    return Kernel(run, packed.nbytes + metadata.nbytes)


type Builder = Callable[[torch.Tensor, torch.Tensor], Kernel]

BUILDERS: tuple[tuple[str, Builder], ...] = (
    ("FP32", partial(_floating, dtype=torch.float32)),
    ("FP16", partial(_floating, dtype=torch.float16)),
    ("BF16", partial(_floating, dtype=torch.bfloat16)),
    ("INT8", _int8),
    ("INT4", _int4),
)
