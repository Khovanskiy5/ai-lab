"""Разреженный словарь Top-K SAE на полных векторах перед down_proj."""

from dataclasses import dataclass
from functools import partial
from math import sqrt
from typing import TYPE_CHECKING

import torch
from torch.nn import functional

from llm_trace.numerics._tensor_ops import backward
from llm_trace.numerics._values import array, numbers

if TYPE_CHECKING:
    from collections.abc import Callable

    from llm_trace.numerics._values import Payload

CODE_SIZE = 24
MIN_SAMPLE, MIN_SCALE = 8, 1e-8
SEED = 42
LEARNING_RATE = 0.003


def _initial(sample: torch.Tensor) -> torch.Tensor:
    # Локальный генератор: смена признака не меняет ни словарь, ни ГПСЧ модели.
    rng = torch.Generator(device=sample.device).manual_seed(SEED)
    order = torch.randperm(len(sample), generator=rng, device=sample.device)
    order = order.repeat(1 + CODE_SIZE // len(sample))
    seeds = sample[order[:CODE_SIZE]]
    noise = torch.randn(seeds.shape, device=sample.device, generator=rng)
    amplitude = 0.1 / sqrt(sample.size(1))
    return functional.normalize(seeds + noise * amplitude)


@dataclass(frozen=True)
class _Dictionary:
    encoder: torch.Tensor
    bias: torch.Tensor
    decoder: torch.Tensor
    top_k: int
    steps: int

    @classmethod
    def learn(cls, sample: torch.Tensor, *, steps: int, top_k: int) -> _Dictionary:
        initial = _initial(sample)
        dictionary = cls(
            (initial * 0.5).requires_grad_(),
            sample.new_zeros(CODE_SIZE, requires_grad=True),
            initial.clone().requires_grad_(),
            top_k,
            steps,
        )
        dictionary._train(sample)
        return dictionary

    def encode(self, sample: torch.Tensor) -> torch.Tensor:
        activated = (sample @ self.encoder.T + self.bias).relu()
        peaks, indices = activated.topk(self.top_k, dim=1)
        code = sample.new_zeros(len(sample), len(self.bias))
        return code.scatter(1, indices, peaks)

    def transform(self, raw: Features, *, center: torch.Tensor, scale: torch.Tensor) -> Features:
        encode = partial(self._project, center=center, scale=scale)
        directions = functional.normalize(self.decoder) * scale
        code = encode(raw.sample)
        metrics = _metrics(raw.sample - center, code, directions=directions)
        return Features(
            code,
            encode(raw.activation),
            directions,
            {"steps": self.steps, "k": self.top_k, **metrics},
            encode,
        )

    def _project(
        self, raw: torch.Tensor, *, center: torch.Tensor, scale: torch.Tensor
    ) -> torch.Tensor:
        return self.encode((raw - center) / scale)

    def _train(self, sample: torch.Tensor) -> None:
        optimizer = self._optimizer()
        with torch.enable_grad():
            for _ in range(self.steps):
                restored = self.encode(sample) @ functional.normalize(self.decoder)
                loss = (restored - sample).square().sum(1).mean()
                optimizer.zero_grad(set_to_none=True)
                backward(loss)
                optimizer.step()

    def _optimizer(self) -> torch.optim.Optimizer:
        weights = [self.encoder, self.bias, self.decoder]
        return torch.optim.Adam(weights, lr=LEARNING_RATE)


def _metrics(centered: torch.Tensor, code: torch.Tensor, *, directions: torch.Tensor) -> Payload:
    residual = centered - code @ directions
    mse = residual.square().mean()
    baseline = centered.square().mean()
    active = (code > 0).sum(0)
    return {
        "width": CODE_SIZE,
        "mse": mse.item(),
        "baseline_mse": baseline.item(),
        "explained": (1 - mse / baseline).item(),
        "l0": active.sum().item() / len(code),
        "dead": (active == 0).sum().item(),
    }


@dataclass(frozen=True)
class Features:
    sample: torch.Tensor
    activation: torch.Tensor
    directions: torch.Tensor | None = None
    metrics: Payload | None = None
    encode: Callable[[torch.Tensor], torch.Tensor] | None = None

    def fit(self, steps: int, top_k: int) -> Features:
        center = self.sample.mean(0)
        centered = self.sample - center
        scale = self._scale(centered)
        sample = centered / scale
        dictionary = _Dictionary.learn(sample, steps=steps, top_k=top_k)
        return dictionary.transform(self, center=center, scale=scale)

    def select(self, index: int | None) -> int:
        if index is not None:
            return index
        last = self.activation[-1]
        if last.any():
            return int(last.abs().argmax().item())
        peak = self.sample.abs().amax(0)
        return int(peak.argmax().item())

    def describe(self, index: int) -> Payload:
        peak = self.sample.abs().amax(0)
        last = self.activation[-1]
        width = self.sample.size(1)
        if self.directions is None:
            shortlist = numbers(peak.topk(min(8, width)).indices)
        else:
            shortlist = range(width)
        return {
            "index": index,
            "distribution": _distribution(self.sample.select(1, index)),
            "sae": self.metrics,
            "last": last[index].item(),
            "choices": [
                {
                    "index": feature,
                    "peak": peak[feature].item(),
                    "last": last[feature].item(),
                    "hits": self.sample.select(1, feature).count_nonzero().item(),
                }
                for feature in shortlist
            ],
        }

    def _scale(self, centered: torch.Tensor) -> torch.Tensor:
        scale = centered.square().sum(1).mean().sqrt()
        if len(self.sample) < MIN_SAMPLE or scale.item() < MIN_SCALE:
            msg = "Для SAE нужны хотя бы 8 позиций с различающимися активациями."
            raise ValueError(msg)
        return scale


def _distribution(column: torch.Tensor) -> Payload:
    low, high = column.aminmax()
    edges = torch.linspace(
        low.item(),
        high.item(),
        9,
        dtype=torch.float64,
    )
    if low == high:
        edges = edges[:2]
    observations = column.double().cpu().contiguous()
    indices = torch.bucketize(observations, edges[1:-1], right=True)
    return {
        "edges": array(edges),
        "counts": numbers(torch.bincount(indices, minlength=len(edges) - 1)),
        "mean": column.mean().item(),
        "std": column.std(correction=0).item(),
        "values": array(column),
    }
