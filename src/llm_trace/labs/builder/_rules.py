"""Фиксированная проверка на новых парах операндов, без участия в оптимизации."""

from dataclasses import dataclass, field
from itertools import combinations_with_replacement, product
from operator import add, mul, sub
from types import MappingProxyType
from typing import TYPE_CHECKING

import torch

from llm_trace.labs.builder._data import TEXT, Examples
from llm_trace.labs.builder._metrics import predictions
from llm_trace.labs.builder._training import scalar
from llm_trace.numerics._values import numbers

if TYPE_CHECKING:
    from llm_trace.labs.builder._data import Config
    from llm_trace.numerics._values import Payload

MODULUS = 11
_SPLIT_SEED = 17


_OPERATIONS = MappingProxyType({"add": add, "subtract": sub, "multiply": mul})


def _reserved() -> set[tuple[int, int]]:
    # Обе перестановки пары остаются вместе, в том числе для коммутативных правил.
    pairs = list(combinations_with_replacement(range(MODULUS), 2))
    generator = torch.Generator().manual_seed(_SPLIT_SEED)
    order = numbers(torch.randperm(len(pairs), generator=generator))
    return {pairs[index] for index in order[::3]}


def _partition(task: str) -> tuple[list[str], list[str]]:
    reserved = _reserved()
    groups: tuple[list[str], list[str]] = ([], [])
    for left, right in product(range(MODULUS), repeat=2):
        target = _OPERATIONS[task](left, right) % MODULUS
        if (min(left, right), max(left, right)) in reserved:
            groups[1].append(f"{left} {right} {target}")
        else:
            groups[0].append(f"{left} {right} {target}")
    return groups


def _accuracy(logits: torch.Tensor, batch: Examples) -> float:
    correct = (logits.argmax(-1) == batch.labels).sum().item()
    return correct / len(batch.lines)


@dataclass(eq=False)
class Holdout:
    batch: Examples
    loss: list[float] = field(default_factory=list)
    train_accuracy: list[float] = field(default_factory=list)
    test_accuracy: list[float] = field(default_factory=list)
    scores: torch.Tensor = field(init=False)

    def measure(
        self,
        train: Examples,
        logits: torch.Tensor,
        *,
        test: tuple[torch.Tensor, torch.Tensor, torch.Tensor],
    ) -> None:
        loss, scores, _ = test
        self.loss.append(scalar(loss))
        self.train_accuracy.append(_accuracy(logits, train))
        self.test_accuracy.append(_accuracy(scores, self.batch))
        self.scores = scores

    def report(self) -> Payload:
        return {
            "modulus": MODULUS,
            "loss": self.loss.copy(),
            "train_accuracy": self.train_accuracy.copy(),
            "test_accuracy": self.test_accuracy.copy(),
            "predictions": predictions(self.scores, self.batch),
        }


def batches(config: Config, examples: object) -> tuple[Examples, Holdout | None]:
    if config.task == TEXT:
        return Examples(examples, config.context), None
    train, test = _partition(config.task)
    vocabulary = list(map(str, range(MODULUS)))
    return Examples(train, config.context, vocabulary), Holdout(
        Examples(test, config.context, vocabulary)
    )
