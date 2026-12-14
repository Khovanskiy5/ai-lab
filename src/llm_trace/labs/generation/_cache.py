"""Сопоставление полного прохода с чистым и изменённым кэшем."""

from time import perf_counter
from typing import TYPE_CHECKING, NamedTuple, Unpack

import torch

from llm_trace.numerics._tensor_ops import length

if TYPE_CHECKING:
    from llm_trace.numerics._values import Payload
    from llm_trace.qwen._model import ForwardOptions
    from llm_trace.qwen._state import Cache, Prediction
    from llm_trace.trace_model import Tracer


class _Run(NamedTuple):
    output: Prediction
    ms: float

    def describe(self, tracer: Tracer, baseline: torch.Tensor) -> Payload:
        row = self.output.logits[0, -1]
        return {
            "ms": self.ms,
            "leader": tracer.token(int(row.argmax().item())),
            "prob": row.softmax(0)[baseline.argmax()].item(),
            "delta": (row - baseline).abs().max().item(),
        }

    def probe(self, vocabulary: int) -> torch.Tensor:
        row = self.output.logits[0, -1, :vocabulary]
        return row.argmax().view(1, 1)

    def cache(self) -> Cache:
        cache = self.output.past_key_values
        if cache is None:
            msg = "Модель не вернула кэш внимания."
            raise RuntimeError(msg)
        return cache


def _timed(tracer: Tracer, tokens: torch.Tensor, **options: Unpack[ForwardOptions]) -> _Run:
    options["logits_to_keep"] = 1
    start = perf_counter()
    prediction = tracer.model(tokens, **options)
    return _Run(prediction, (perf_counter() - start) * 1000)


def _clear(keys: torch.Tensor, vectors: torch.Tensor, *, position: int) -> list[float]:
    key = keys[0].select(1, position)
    vector = vectors[0].select(1, position)
    norms = [length(key).item(), length(vector).item()]
    key.zero_()
    vector.zero_()
    return norms


class _Trial(NamedTuple):
    tracer: Tracer
    probe: torch.Tensor
    cache: Cache

    def zero_position(self, position: int) -> Payload:
        norms: list[list[float]] = []
        size = 0
        for keys, vectors, _ in self.cache:
            size += keys.nbytes + vectors.nbytes
            norms.append(_clear(keys, vectors, position=position))
        first = self.cache.layers[0]
        return {
            "bytes": size,
            "shape": list(first.keys.shape),
            "norms": norms,
        }

    def compare(self, control: _Run, position: int, *, prefill_ms: float) -> Payload:
        clean = _timed(self.tracer, self.probe, past_key_values=self.cache, use_cache=True)
        # DynamicCache растёт на месте. Возвращаем ровно тот же префикс перед вмешательством.
        self.cache.crop(-1)
        stats = self.zero_position(position)
        changed = _timed(self.tracer, self.probe, past_key_values=self.cache, use_cache=True)
        baseline = control.output.logits[0, -1]
        return {
            **stats,
            "position": position,
            "probe": self.tracer.token(int(self.probe.item())),
            "prefill_ms": prefill_ms,
            "control": control.describe(self.tracer, baseline),
            "clean": clean.describe(self.tracer, baseline),
            "changed": changed.describe(self.tracer, baseline),
        }


def cache_trial(tracer: Tracer, ids: torch.Tensor, *, position: int) -> Payload:
    prefill = _timed(tracer, ids, use_cache=True)
    cache = prefill.cache()
    probe = prefill.probe(len(tracer.tokenizer))
    control = _timed(tracer, torch.cat((ids, probe), 1), use_cache=False)
    return _Trial(tracer, probe, cache).compare(control, position, prefill_ms=prefill.ms)
