"""Контрольные точки одной сборки; промежуточные шаги воспроизводятся с dropout."""

from copy import deepcopy
from typing import TYPE_CHECKING, final

from llm_trace.labs.builder._experiment import BUILT, UPDATED
from llm_trace.labs.builder._validation import bounded_int
from llm_trace.labs.builder._weights import Selection

if TYPE_CHECKING:
    from llm_trace.labs.builder._experiment import Experiment
    from llm_trace.numerics._values import Message, Payload

_MAX_INTERVALS = 10


def _complete(trial: Experiment) -> None:
    if trial.views.phase not in {BUILT, UPDATED}:
        msg = "Сначала завершите текущий шаг."
        raise ValueError(msg)


def _step(trial: Experiment) -> int:
    return len(trial.views.history) - 1


@final
class Timeline:
    def __init__(self, trial: Experiment) -> None:
        # Копируем вместе модель, оптимизатор и генератор, не теряя связей между объектами.
        self._reference = deepcopy(trial)
        self._points = {0: self._reference}
        self._last = 0
        self._selection = Selection("output.weight", trial.examples.first)

    def pin(self, trial: Experiment) -> None:
        _complete(trial)
        self._reference = deepcopy(trial)

    def select(self, trial: Experiment, message: Message) -> None:
        self._selection = Selection.parse(trial.model, message)

    def restore(self, trial: Experiment, message: Message) -> Experiment:
        _complete(trial)
        step = bounded_int(message.get("step"), "Шаг", low=0, high=self._last)
        points = {**self._points, _step(self._reference): self._reference}
        start = max(index for index in points if index <= step)
        restored = deepcopy(points[start])
        if start < step:
            restored.start(step - start)
            restored.backward()
            restored.update()
        restored.views.surface = trial.views.surface
        restored.views.comparison = trial.views.comparison
        return restored

    def report(self, trial: Experiment) -> Payload:
        self._record(trial)
        reference = self._reference
        weights = trial.views.snapshot.weights
        return {
            "last": self._last,
            "reference": _step(reference),
            "loss": reference.views.history[-1],
            "weights": weights.report(trial.model, self._selection, reference=reference.model),
        }

    def _record(self, trial: Experiment) -> None:
        step = _step(trial)
        if step <= self._last:
            return
        self._last = step
        # На длинном опыте увеличиваем интервал, а не число копий модели.
        interval = trial.config.limit // _MAX_INTERVALS
        if step - max(self._points) >= interval:
            self._points[step] = deepcopy(trial)
