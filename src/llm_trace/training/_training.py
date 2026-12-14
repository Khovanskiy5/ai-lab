"""Измерения и ранняя остановка при сравнении вариантов обучения."""

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING, TypedDict, TypeGuard, final

import torch

from llm_trace.numerics._tensor_ops import tensor_call
from llm_trace.training._dataset import encode
from llm_trace.training._model import SymbolForecast, next_symbol_loss
from llm_trace.training._options import STEPS

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.training._dataset import Dataset
    from llm_trace.training._options import Variant
    from llm_trace.training._transformer import TinyTransformer

BATCH = 8
PROBE_POSITION = 5


class Metrics(TypedDict):
    train: float
    validation: float
    correct: float
    prediction: str


@torch.no_grad()
def measure(model: TinyTransformer, train: torch.Tensor, *, validation: torch.Tensor) -> Metrics:
    """Оценивает модель без обновления параметров.

    Returns:
        Ошибки и прогноз для проверочной позиции.
    """
    model.eval()
    scores = tensor_call(model, validation[..., :-1])
    loss = next_symbol_loss(scores, validation)
    # В первой проверочной строке сразу после «кот б» идёт «е».
    forecast = SymbolForecast.from_scores(scores[0], validation[0], position=PROBE_POSITION)
    return {
        "train": model.loss(train).item(),
        "validation": loss.item(),
        "correct": forecast.correct,
        "prediction": model.alphabet[forecast.leader],
    }


@final
class _Selection:
    def __init__(self, model: TinyTransformer, patience: int | None) -> None:
        self.best = 0
        self._patience = patience
        self._checkpoint = deepcopy(model.state_dict()) if patience else None

    def should_stop(self, model: TinyTransformer, history: list[Metrics]) -> bool:
        step = len(history) - 1
        if history[step]["validation"] < history[self.best]["validation"]:
            self.best = step
            if self._patience:
                self._checkpoint = deepcopy(model.state_dict())
            return False
        return bool(self._patience and step - self.best >= self._patience)

    def restore(self, model: TinyTransformer) -> int:
        if self._checkpoint is None:
            return STEPS
        model.load_state_dict(self._checkpoint)
        return self.best


@dataclass(frozen=True)
class TrainingRun:
    model: TinyTransformer
    train: torch.Tensor
    check: torch.Tensor

    @classmethod
    def prepare(cls, model: TinyTransformer, dataset: Dataset, *, count: int) -> TrainingRun:
        train = encode(dataset[0][:count], model.alphabet)
        check = encode(dataset[1], model.alphabet)
        return cls(model, train, check)

    def fit(self, test: list[str], patience: int | None) -> Payload:
        history = [self._measure()]
        selection = _Selection(self.model, patience)
        for step in range(1, STEPS + 1):
            self._update(step)
            history.append(self._measure())
            if selection.should_stop(self.model, history):
                break
        selected = selection.restore(self.model)
        with torch.no_grad():
            test_loss = self.model.loss(encode(test, self.model.alphabet)).item()
        return {
            "history": history,
            "best": selection.best,
            "selected": selected,
            "parameters": sum(parameter.numel() for parameter in self.model.parameters()),
            "test": test_loss,
        }

    def _measure(self) -> Metrics:
        return measure(self.model, self.train, validation=self.check)

    def _update(self, step: int) -> None:
        # В каждом варианте восемь строк на шаг; для одной фразы это восемь копий.
        start = (step - 1) * BATCH
        indices = torch.arange(start, step * BATCH) % len(self.train)
        self.model.train()
        self.model.update_weights(self.train[indices])


def is_variant(options: Message) -> TypeGuard[Variant]:
    dimensions = (options.get("width", 0), options.get("count", 0))
    if not all(isinstance(size, int) for size in dimensions):
        return False
    return (
        isinstance(options.get("patience"), int | None)
        and isinstance(options.get("dropout", 0), int | float)
        and isinstance(options.get("decay", 0), int | float)
    )
