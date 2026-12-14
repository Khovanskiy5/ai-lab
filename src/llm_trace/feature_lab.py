"""Нейроны MLP, вклад входных эмбеддингов и локальный разреженный словарь Qwen."""

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

import torch

from llm_trace import trace_model
from llm_trace.labs.features._atlas import Atlas
from llm_trace.labs.features._dictionary import Features
from llm_trace.labs.features._edit import ATLAS, NEURON, SAE, Options
from llm_trace.labs.features._gradient import gradient
from llm_trace.labs.features._microscope import Microscope
from llm_trace.labs.features._sample import ROW_LIMIT, Projection, encode
from llm_trace.numerics._values import integer, numbers

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload

GRADIENT = "gradient"
GRADIENT_LIMIT = 24
TARGET_LIMIT = 12


def _prediction(tracer: trace_model.Tracer, scores: torch.Tensor, *, target: int) -> Payload:
    return {
        "leader": tracer.token(int(scores.argmax().item())),
        "logit": scores[target].item(),
        "probability": scores.softmax(-1)[target].item(),
        "rank": 1 + (scores > scores[target]).sum().item(),
    }


def _goal(tracer: trace_model.Tracer, scores: torch.Tensor, *, target: int) -> Payload:
    return {
        "target": tracer.token(target),
        "target_id": target,
        "before": _prediction(tracer, scores, target=target),
    }


@dataclass(frozen=True)
class _Experiment:
    tracer: trace_model.Tracer
    ids: torch.Tensor
    candidate: list[int]

    def run(self, operation: str, message: Message) -> Payload:
        if operation == GRADIENT:
            base = trace_model.logits(self.tracer, self.ids)[0]
            target = self._target(base)
            return {
                **_goal(self.tracer, base, target=target),
                **gradient(self.tracer, message, ids=self.ids, target=target),
            }
        depth = len(self.tracer.blocks)
        layer = integer(message.get("layer"), depth, minimum=1)
        return self._intervention(Projection(self.tracer, layer), message)

    def _target(self, base: torch.Tensor) -> int:
        if self.candidate:
            return self.candidate[0]
        return int(base.argmax().item())

    def _intervention(self, projection: Projection, message: Message) -> Payload:
        options = Options.parse(message, projection.module.in_features)
        sample, tokens = projection.sample(message.get("texts"))
        return {
            "layer": projection.layer,
            "scope": options.scope,
            "factor": options.factor,
            "tokens": tokens,
            **self._measure(projection, options, sample=sample, message=message),
        }

    def _measure(
        self, projection: Projection, options: Options, *, sample: torch.Tensor, message: Message
    ) -> Payload:
        if options.steps:
            return self._sparse(projection, options, sample=sample, message=message)
        probe = Microscope(projection)
        with probe.observe(options.steps):
            base, activation = projection.capture(self.ids)
            features = Features(sample, activation)
            report = self._compare(base, features, projection=projection, options=options)
        report.update(probe.describe(features, options.index, message=message))
        return report

    def _sparse(
        self, projection: Projection, options: Options, *, sample: torch.Tensor, message: Message
    ) -> Payload:
        base, activation = projection.capture(self.ids)
        fitted = Features(sample, activation).fit(options.steps, options.top_k)
        if message["operation"] != ATLAS:
            return self._compare(base, fitted, projection=projection, options=options)
        atlas = Atlas.build(sample, fitted.sample, neuron=message.get(NEURON))
        index = atlas.select(fitted, options.index)
        return {
            **atlas.describe(fitted, index, projection=projection, message=message),
            **self._compare(
                base, fitted, projection=projection, options=replace(options, index=index)
            ),
        }

    def _compare(
        self, base: torch.Tensor, features: Features, *, projection: Projection, options: Options
    ) -> Payload:
        target = self._target(base)
        altered, details = options.apply(projection, self.ids, features=features)
        return {
            **details,
            **_goal(self.tracer, base, target=target),
            "after": _prediction(self.tracer, altered, target=target),
        }


def _candidate(tracer: trace_model.Tracer, text: object) -> list[int]:
    if isinstance(text, str) and not text:
        return []
    return numbers(encode(tracer, text, limit=TARGET_LIMIT)[0])


@torch.inference_mode(mode=False)
@torch.no_grad()
def feature_lab(tracer: trace_model.Tracer, message: Message) -> Payload:
    """Включает граф только для производной по входу и обучения словаря.

    Returns:
        Результат опыта с нейроном, словарём или входом модели.

    Raises:
        ValueError: Неизвестный вид опыта.
    """
    operation = message.get("operation")
    if not isinstance(operation, str) or operation not in {NEURON, SAE, GRADIENT, ATLAS}:
        msg = "Неизвестный опыт с признаками."
        raise ValueError(msg)
    limit = GRADIENT_LIMIT if operation == GRADIENT else ROW_LIMIT
    ids = encode(tracer, message.get("prompt"), limit=limit)
    candidate = _candidate(tracer, message.get("target", ""))
    return {
        "operation": operation,
        "prompt": message["prompt"],
        "candidate": [tracer.token(token) for token in candidate],
        **_Experiment(tracer, ids, candidate).run(operation, message),
    }
