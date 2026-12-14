"""Учебный UMAP для двух коротких путей: полный граф без случайных отрицательных пар."""

import math

import torch

NEIGHBORS = 8
BISECTION = 32
ITERATIONS = 100
PRECISION = 1e-10


def _scales(gaps: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    # Двоичный поиск локальной ширины, при которой сумма весов близка к log₂(k).
    lower = torch.zeros_like(gaps.narrow(1, 0, 1))
    upper = torch.ones_like(lower) * NEIGHBORS
    for _ in range(BISECTION):
        trial = (lower + upper) / 2
        weights = torch.exp(-gaps / trial) * mask
        small = weights.sum(1, keepdim=True) < math.log2(NEIGHBORS)
        lower = torch.where(small, trial, lower)
        upper = torch.where(small, upper, trial)
    return upper


def _neighbors(distances: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    # Исключаем себя и точные копии, но сохраняем соседей на равном расстоянии.
    positive = distances > PRECISION
    masked = distances.masked_fill(~positive, torch.inf)
    ordered = masked.sort(dim=1)[0]
    last = min(NEIGHBORS, len(distances)) - 1
    closest = ordered.narrow(1, 0, 1)
    positive &= distances <= ordered.narrow(1, last, 1)
    return (distances - closest).clamp_min(0), positive


def _graph(vectors: torch.Tensor) -> torch.Tensor:
    offsets = vectors.unsqueeze(1) - vectors
    distances = offsets.square().sum(-1).sqrt()
    gaps, mask = _neighbors(distances)
    weights = torch.exp(-gaps / _scales(gaps, mask)) * mask
    return weights + weights.T - weights * weights.T


def _gradient(points: torch.Tensor, graph: torch.Tensor) -> torch.Tensor:
    # Градиент перекрёстной энтропии нечёткого графа при a = b = 1.
    offsets = points.unsqueeze(1) - points
    squared = offsets.square().sum(-1)
    similarity = (1 + squared).reciprocal()
    coefficients = 2 * (graph - similarity) / squared.clamp_min(PRECISION)
    return (coefficients.unsqueeze(-1) * offsets).sum(1)


def layout(vectors: torch.Tensor, initial: torch.Tensor) -> torch.Tensor:
    """Стартует с общей PCA; равные строки сохраняют одинаковые координаты.

    Returns:
        Совместная нелинейная проекция двух путей с нулевым средним.
    """
    graph = _graph(vectors)
    points = initial.clone()
    for step in range(ITERATIONS):
        gradient = _gradient(points, graph)
        rate = (1 - step / ITERATIONS) / 2
        points -= rate * gradient / (1 + gradient.abs())
    return points - points.mean(0)
