"""Снимки активаций, прогнозов и весов учебной модели."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Self

import torch

from llm_trace.labs.builder._weights import Weights
from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import array, numbers

if TYPE_CHECKING:
    from llm_trace.labs.builder._data import Examples
    from llm_trace.labs.builder._decoder import Decoder, Trace
    from llm_trace.numerics._values import Payload


def _activation(tensor: torch.Tensor, position: torch.Tensor) -> Payload:
    vector = tensor.detach()[0, position]
    gradient = None if tensor.grad is None else tensor.grad[0, position]
    return {
        "shape": list(tensor.shape),
        "rms": vector.square().mean().sqrt().item(),
        "gradient": None if gradient is None else length(gradient).item(),
        "values": array(vector),
        "derivatives": None if gradient is None else array(gradient),
    }


def describe(trace: Trace, position: torch.Tensor) -> list[Payload]:
    return [
        {
            "layer": layer,
            "name": name,
            **_activation(tensor, position),
            "attention": weights,
        }
        for layer, name, tensor, weights in trace
    ]


def predictions(logits: torch.Tensor, examples: Examples) -> list[Payload]:
    probabilities = logits.softmax(-1)
    winners = numbers(probabilities.argmax(-1))
    return [
        {
            "tokens": tokens,
            "target": examples.targets[index],
            "guess": examples.words[winners[index]],
            "probability": probabilities[index, examples.labels[index]].item(),
        }
        for index, tokens in enumerate(examples.inputs)
    ]


def _metric(name: str, weight: torch.Tensor, *, previous: torch.Tensor | None) -> Payload:
    change = None if previous is None else length(weight - previous).item()
    gradient = None if weight.grad is None else length(weight.grad).item()
    return {
        "name": name,
        "shape": list(weight.shape),
        "count": weight.numel(),
        "norm": length(weight).item(),
        "gradient": gradient,
        "change": change,
    }


@dataclass(frozen=True)
class Snapshot:
    metrics: list[Payload]
    probe: Payload
    weights: Weights

    @classmethod
    @torch.no_grad()
    def capture(
        cls,
        model: Decoder,
        first: int,
        *,
        previous: dict[str, torch.Tensor] | None = None,
    ) -> Self:
        # Норма изменения относится ко всему тензору, а проба — к одной строке.
        before = {} if previous is None else previous
        metrics = [
            _metric(name, weight, previous=before.get(name))
            for name, weight in model.named_parameters()
        ]
        output = model.output.weight
        return cls(
            metrics=metrics,
            weights=Weights(
                before, {name: weight.grad for name, weight in model.named_parameters()}
            ),
            probe={
                "before": array(before.get("output.weight", output)[first]),
                "gradient": None if output.grad is None else array(output.grad[first]),
                "after": array(output[first]),
            },
        )
