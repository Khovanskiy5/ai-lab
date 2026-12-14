"""Учебный декодер: одна модель, один набор примеров и один незавершённый шаг на сеанс."""

import typing as _typing

import torch as _torch

from llm_trace.labs.builder import _data, _experiment, _history, _validation

if _typing.TYPE_CHECKING:
    from llm_trace.numerics import _values

ACTIVATIONS = _data.ACTIVATIONS
MAX_STEPS = _data.MAX_STEPS
OPTIMIZERS = _data.OPTIMIZERS
_BUILD = "build"
_INSPECT = "inspect"
_RULE_BATCH = 50


def _train(trial: _experiment.Experiment, message: _values.Message) -> None:
    requested = message.get("steps", 1)
    limit = 10 if trial.config.task == _data.TEXT else _RULE_BATCH
    steps = _validation.bounded_int(requested, "Число шагов", low=1, high=limit)
    trial.start(steps)
    trial.backward()
    trial.update()


def _apply(trial: _experiment.Experiment, message: _values.Message) -> None:
    operation = message.get("operation")
    if operation == _INSPECT:
        return
    match operation:
        case "train":
            _train(trial, message)
        case "surface":
            trial.views.surface.configure(message, trial.config.width)
        case "compare":
            trial.views.comparison = trial.compare()
        case "forward":
            trial.start()
        case "backward":
            trial.backward()
        case "update":
            trial.update()
        case _:
            msg = "Неизвестная команда конструктора."
            raise ValueError(msg)


class BuilderLab:
    """Один экземпляр на соединение. Команда build заменяет весь эксперимент."""

    def __init__(self) -> None:
        """Начинает сеанс без модели."""
        self._experiment: _experiment.Experiment | None = None
        self._timeline: _history.Timeline | None = None

    @_torch.inference_mode(mode=False)
    @_torch.enable_grad()
    def run(self, message: object) -> _values.Payload:
        """Выполняет команду текущего сеанса.

        Returns:
            Снимок эксперимента после команды.

        Raises:
            ValueError: Команда некорректна или модель ещё не собрана.
        """
        if not _validation.is_message(message):
            msg = "Нужна команда конструктора."
            raise ValueError(msg)
        if message.get("operation") == _BUILD:
            config = _data.configuration(message.get("config", {}))
            self._experiment = _experiment.Experiment(config, message.get("examples"))
            self._timeline = _history.Timeline(self._experiment)
        elif self._experiment is None or self._timeline is None:
            msg = "Сначала соберите модель."
            raise ValueError(msg)
        else:
            self._command(self._experiment, message, timeline=self._timeline)
        timeline = self._timeline.report(self._experiment)
        return {**self._experiment.report(), "timeline": timeline}

    def _command(
        self,
        trial: _experiment.Experiment,
        message: _values.Message,
        *,
        timeline: _history.Timeline,
    ) -> None:
        match message.get("operation"):
            case "weights":
                timeline.select(trial, message)
            case "bookmark":
                timeline.pin(trial)
            case "restore":
                self._experiment = timeline.restore(trial, message)
            case _:
                _apply(trial, message)
