"""Штраф за повторы и фильтры распределения следующего токена."""

from typing import Protocol, TypedDict

import torch


class Settings(TypedDict):
    temperature: float
    top_k: int
    top_p: float
    min_p: float
    repetition: float


class _Context(Protocol):
    def unique(self) -> torch.Tensor: ...


def _penalize(row: torch.Tensor, seen: torch.Tensor, *, repetition: float) -> torch.Tensor:
    scores = row.clone()
    old = scores[seen]
    negative = old < 0
    scores[seen] = torch.where(negative, old * repetition, old / repetition)
    return scores


def _probabilities(ranked: torch.Tensor, settings: Settings) -> torch.Tensor:
    temperature = settings["temperature"]
    top_p, min_p = settings["top_p"], settings["min_p"]
    probs = (ranked.double() - ranked[0]) / temperature
    probs = probs.softmax(0).float()
    # Включаем и первый токен, на котором накопленная масса достигла top-p.
    if top_p < 1:
        excluded = probs.cumsum(0)[:-1] >= top_p
        probs[1:].masked_fill_(excluded, 0)
    probs[probs < min_p * probs[0]] = 0
    return probs / probs.sum()


def distribution(row: torch.Tensor, context: _Context, *, settings: Settings) -> torch.Tensor:
    scores = _penalize(row, context.unique(), repetition=settings["repetition"])
    if not settings["temperature"]:
        best = scores.argmax()
        scores.zero_()
        scores[best] = 1
        return scores
    top_k = settings["top_k"]
    if top_k:
        ranked, ids = scores.topk(top_k)
    else:
        ranked, ids = scores.sort(descending=True)
    return scores.zero_().scatter_(0, ids, _probabilities(ranked, settings))
