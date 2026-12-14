"""Вклад входных эмбеддингов: производные, замены и интеграл по пути."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch

from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import array, integer, numbers

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer

SPACE, ZERO = "space", "zero"
MAX_STEPS = 16


@dataclass(frozen=True)
class _Path:
    tracer: Tracer
    target: int
    inputs: torch.Tensor
    reference: torch.Tensor

    def describe(self, ids: torch.Tensor, steps: int, *, baseline: str) -> Payload:
        logit, derivative = self._derivative(self.inputs)
        return {
            "steps": steps,
            "baseline": baseline,
            "logit": logit,
            "tokens": [self.tracer.token(token) for token in numbers(ids[0])],
            **_peaks(self.inputs, derivative),
            "effects": array(self._effects(logit)),
            **(self._integrate(steps, logit) if steps else {}),
        }

    def _weight(self) -> torch.Tensor:
        # У Qwen выходная проекция без смещения. Достаточно одной строки,
        # а не графа по всему словарю и связанной с ним таблице эмбеддингов.
        projection = self.tracer.model.lm_head
        return projection.weight[self.target].detach()

    def _score(self, embeddings: torch.Tensor) -> torch.Tensor:
        decoder = self.tracer.model.model
        hidden = decoder(inputs_embeds=embeddings, use_cache=False).last_hidden_state
        return hidden[0, -1] @ self._weight()

    @torch.enable_grad()
    def _derivative(self, embeddings: torch.Tensor) -> tuple[float, torch.Tensor]:
        leaf = embeddings.detach().requires_grad_()
        logit = self._score(leaf)
        derivative = torch.autograd.grad(logit, leaf)[0]
        return logit.item(), derivative.detach()

    def _effects(self, logit: float) -> torch.Tensor:
        # В каждой строке подменяем только один эмбеддинг.
        count = self.inputs.size(1)
        positions = torch.arange(count)
        controls = self.inputs.expand(count, -1, -1).clone()
        controls[positions, positions] = self.reference[0]
        decoder = self.tracer.model.model
        states = decoder(inputs_embeds=controls, use_cache=False).last_hidden_state
        return logit - states.select(1, -1) @ self._weight()

    def _integrate(self, steps: int, logit: float) -> Payload:
        integrated = self._contributions(steps)
        start = self._score(self.reference).item()
        estimate = integrated.sum().item()
        return {
            "integrated": array(integrated),
            "start": start,
            "difference": logit - start,
            "estimate": estimate,
            "error": abs(estimate - (logit - start)),
        }

    def _contributions(self, steps: int) -> torch.Tensor:
        # Середины отрезков: один граф за раз, цель одинакова по всему пути.
        delta = self.inputs - self.reference
        total = torch.zeros_like(self.inputs)
        for step in range(steps):
            midpoint = (step + 0.5) / steps
            _, part = self._derivative(self.reference + delta * midpoint)
            total.add_(part)
        return (total * delta / steps).sum(-1)[0]


def _reference(
    tracer: Tracer, ids: torch.Tensor, *, inputs: torch.Tensor, baseline: str
) -> torch.Tensor:
    if baseline == ZERO:
        return torch.zeros_like(inputs)
    # Один пробел допустим как точка отсчёта.
    # Базовая позиция — только пробел, без служебных токенов начала и конца.
    add_special_tokens = False
    space = tracer.tokenizer.encode(" ", add_special_tokens=add_special_tokens)
    if len(space) != 1:
        msg = "Для этой модели выберите нулевой вход."
        raise ValueError(msg)
    tokens = torch.full_like(ids, space[0])
    return tracer.model.model.embed_tokens(tokens).detach()


def _peaks(inputs: torch.Tensor, gradient: torch.Tensor) -> Payload:
    peak = gradient[0].abs().argmax(dim=-1, keepdim=True)
    return {
        "norm": array(length(gradient[0], dim=-1)),
        "peak_index": numbers(peak.flatten()),
        "peak_input": array(inputs[0].gather(1, peak).flatten()),
        "peak_gradient": array(gradient[0].gather(1, peak).flatten()),
        "product": array((gradient * inputs).sum(-1)[0]),
    }


def gradient(tracer: Tracer, message: Message, *, ids: torch.Tensor, target: int) -> Payload:
    steps = integer(message.get("steps", 6), MAX_STEPS)
    baseline = message.get("baseline", SPACE)
    if not isinstance(baseline, str) or baseline not in {SPACE, ZERO}:
        msg = "Выберите нулевой вход или повторение пробела."
        raise ValueError(msg)
    inputs = tracer.model.model.embed_tokens(ids).detach()
    reference = _reference(tracer, ids, inputs=inputs, baseline=baseline)
    return _Path(tracer, target, inputs, reference).describe(ids, steps, baseline=baseline)
