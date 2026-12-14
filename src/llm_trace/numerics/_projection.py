"""Углы и проекция остаточного потока с сохранением начала координат."""

from typing import TYPE_CHECKING

import torch
from torch.nn.functional import normalize

from llm_trace.numerics._tensor_ops import decompose, length
from llm_trace.numerics._values import array

if TYPE_CHECKING:
    from llm_trace.numerics._values import Payload

MIN_ENERGY = 1e-30
DIMENSIONS = 3


def angles(left: torch.Tensor, right: torch.Tensor) -> torch.Tensor:
    """Сопоставляет направления векторов.

    Returns:
        Углы в градусах вдоль последней оси.
    """
    first = normalize(left.double(), dim=-1)
    second = normalize(right.double(), dim=-1)
    cosine = (first * second).sum(-1)
    return torch.rad2deg(cosine.clamp(-1, 1).acos())


def centered_fraction(spectrum: torch.Tensor, count: int) -> float:
    # После центрирования все векторы могут оказаться нулевыми.
    retained = spectrum[:count].square().sum()
    total = spectrum.square().sum().clamp_min(MIN_ENERGY)
    return (retained / total).item()


def project(vectors: torch.Tensor) -> tuple[list[object], float]:
    """Строит проекцию с сохранением начала координат.

    Returns:
        Координаты и доля сохранённой энергии.
    """
    # Без центрирования: ноль остаётся началом стрелок, а суммы сохраняются.
    left, spectrum, _ = decompose(vectors.double())
    retained = spectrum[..., :DIMENSIONS]
    coords = left[..., :DIMENSIONS] * retained.unsqueeze(-2)
    fraction = retained.square().sum() / spectrum.square().sum()
    return array(coords), fraction.item()


def coordinates(raw: torch.Tensor) -> Payload:
    coords, fraction = project(raw)
    # Соседние тройки блоков разделяют одну граничную точку.
    triples = raw.unfold(0, 3, 2).transpose(1, 2).contiguous()
    changes = raw[1:] - raw[:-1]
    rotations = angles(triples.select(1, 0), triples.select(1, 2))
    return {
        "width": raw.size(1),
        "points": coords,
        "fraction": fraction,
        "local": project(triples)[0],
        "lengths": array(length(raw, dim=-1)),
        "turns": array(angles(raw[:-1], raw[1:])),
        "changes": array(length(changes, dim=-1)),
        "rotations": array(rotations),
    }


def embedding_points(vectors: torch.Tensor) -> tuple[torch.Tensor, float]:
    left, spectrum, _ = decompose(vectors - vectors.mean(0))
    count = min(DIMENSIONS, len(vectors) - 1)
    points = torch.zeros(len(vectors), DIMENSIONS, dtype=torch.float64)
    coords = left[..., :count] * spectrum[:count]
    points.narrow(1, 0, count).copy_(coords)
    return points, centered_fraction(spectrum, count)
