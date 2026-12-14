"""Настройки генерации и выбор ветвей продолжения."""

from dataclasses import dataclass
from math import log
from typing import TYPE_CHECKING, TypedDict

import torch

from llm_trace import trace_model
from llm_trace.labs.generation._filters import Settings, distribution
from llm_trace.numerics._values import integer, is_number, numbers

if TYPE_CHECKING:
    from collections.abc import Iterator

    from llm_trace.numerics._values import Message

MAX_PATH = 32
BEAM = "beam"
DEFAULT_TOP_K = 40
DEFAULT_SEED = 42
MAX_SEED = 2_147_483_647
type Beam = tuple[float, list[int]]
type Paths = tuple[list[int], list[int]]


class Branch(TypedDict):
    path: list[int]
    score: float
    tokens: list[str]


def _real(number: object, *, low: float = 0, high: float = 1) -> float:
    if not is_number(number) or not low <= number <= high:
        error = f"Ожидается число от {low} до {high}."
        raise ValueError(error)
    return number


def settings_for(message: Message) -> Settings:
    return Settings(
        temperature=_real(message.get("temperature", 1), high=3),
        top_k=integer(message.get("top_k", DEFAULT_TOP_K), 1000),
        top_p=_real(message.get("top_p", 1)),
        min_p=_real(message.get("min_p", 0)),
        repetition=_real(message.get("repetition", 1), low=0.5, high=3),
    )


@dataclass(frozen=True)
class _Search:
    tracer: trace_model.Tracer
    width: int
    seed: int
    settings: Settings
    prefix: list[int]

    def run(self, path: list[int], steps: int) -> list[Branch]:
        beams: list[Beam] = [(0, path)]
        for _ in range(steps):
            live, pool = self._partition(beams)
            if not live:
                break
            # Завершённые ветви конкурируют без дописок.
            pool.extend(self._expand(live))
            beams = sorted(pool, reverse=True)[: self.width or 1]
        return [self._describe(beam) for beam in beams]

    def _partition(self, beams: list[Beam]) -> tuple[list[Beam], list[Beam]]:
        live: list[Beam] = []
        finished: list[Beam] = []
        for beam in beams:
            path = beam[1]
            if path and path[-1] == self.tracer.tokenizer.eos_token_id:
                finished.append(beam)
            else:
                live.append(beam)
        return live, finished

    def _expand(self, live: list[Beam]) -> Iterator[Beam]:
        batch = torch.tensor([self.prefix + beam[1] for beam in live])
        rows = trace_model.logits(self.tracer, batch)
        for beam, context, row in zip(live, batch, rows, strict=True):
            yield from self._extend(beam, row, context=context)

    def _extend(self, beam: Beam, row: torch.Tensor, *, context: torch.Tensor) -> Iterator[Beam]:
        branch = beam[1]
        scores = row[: len(self.tracer.tokenizer)]
        probs = distribution(scores, context, settings=self.settings)
        for token in self._choices(probs, len(branch)):
            if probs[token]:
                likelihood = log(probs[token].item())
                yield beam[0] + likelihood, [*branch, token]

    def _choices(self, probs: torch.Tensor, depth: int) -> list[int]:
        if self.width:
            return numbers(probs.topk(self.width).indices)
        # Серия одиночных шагов даёт тот же путь, что и длинный запуск.
        rng = torch.Generator().manual_seed(self.seed + depth)
        return numbers(torch.multinomial(probs, 1, generator=rng))

    def _describe(self, beam: Beam) -> Branch:
        score, path = beam
        tokens = [self.tracer.token(token) for token in path]
        return {"path": path, "score": score, "tokens": tokens}


def generate(
    tracer: trace_model.Tracer, message: Message, *, paths: Paths, settings: Settings
) -> list[Branch]:
    prefix, path = paths
    steps = integer(message.get("steps", 1), 8, minimum=1)
    width = 0
    if message["operation"] == BEAM:
        width = integer(message.get("beam", 3), 3, minimum=1)
    seed = integer(message.get("seed", DEFAULT_SEED), MAX_SEED)
    return _Search(tracer, width, seed, settings, prefix).run(
        path, min(steps, MAX_PATH - len(path))
    )
