"""Послойные ранги и вероятности кандидатов следующего токена."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from llm_trace.labs.generation._filters import distribution
from llm_trace.numerics._values import numbers

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.labs.generation._filters import Settings
    from llm_trace.numerics._values import Payload
    from llm_trace.trace_model import Tracer

SHORTLIST = 6


@dataclass(frozen=True)
class _Candidate:
    token_id: int
    token: str
    filtered: float
    race: list[dict[str, float]] = field(default_factory=list)

    def record(self, row: Tensor, probs: Tensor) -> None:
        rank = 1 + (row > row[self.token_id]).sum().item()
        probability = probs[self.token_id].item()
        self.race.append({"rank": rank, "prob": probability})

    def describe(self) -> Payload:
        return {
            "id": self.token_id,
            "token": self.token,
            "filtered": self.filtered,
            "race": self.race,
        }


def _candidates(tracer: Tracer, final: Tensor, *, filtered: Tensor) -> list[_Candidate]:
    indices = numbers(final.topk(SHORTLIST).indices)
    for token in numbers(filtered.topk(SHORTLIST).indices):
        if filtered[token] and token not in indices:
            indices.append(token)
    candidates: list[_Candidate] = []
    for index in indices:
        probability = filtered[index].item()
        candidates.append(_Candidate(index, tracer.token(index), probability))
    return candidates


def _leaders(tracer: Tracer, logits: Tensor, *, candidates: list[_Candidate]) -> list[str]:
    leaders: list[str] = []
    for row in logits:
        # Считаем ранги по одной позиции линзы, без тензора слои × кандидаты × словарь.
        probs = row.softmax(0)
        leaders.append(tracer.token(int(row.argmax().item())))
        for candidate in candidates:
            candidate.record(row, probs)
    return leaders


def race(tracer: Tracer, ids: Tensor, *, settings: Settings) -> Payload:
    _, logits, _ = tracer.read_states(ids)
    # В выходной матрице Qwen есть строки без соответствующих токенов.
    final = logits[-1, : len(tracer.tokenizer)]
    filtered = distribution(final, ids[0], settings=settings)
    candidates = _candidates(tracer, final, filtered=filtered)
    leaders = _leaders(tracer, logits, candidates=candidates)
    return {
        "leaders": leaders,
        "candidates": [candidate.describe() for candidate in candidates],
        "kept": filtered.count_nonzero().item(),
    }
