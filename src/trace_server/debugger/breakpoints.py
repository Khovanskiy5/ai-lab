"""Проверка точек останова и условий наблюдения до их применения."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from llm_trace.experiments import integer as number
from llm_trace.tensors import is_list, is_number
from trace_server.protocol import is_command

if TYPE_CHECKING:
    from llm_trace.inspection import Frame
    from trace_server.protocol import Command

MAX_THRESHOLD = 100_000
MAX_DELAY_MS = 2000


@dataclass(frozen=True, slots=True)
class Watch:
    """Нейрон, за которым наблюдают в одном слое."""

    layer: int = 0
    neuron: int = 0
    threshold: float | None = None

    def sample(self, frame: Frame, *, layer: int, bypass: bool) -> Command | None:
        """Сравнивает активацию с порогом по абсолютной величине.

        Returns:
            Значение нейрона и признак срабатывания условия.
        """
        if bypass or layer != self.layer:
            return None
        activation = float(frame["neurons"][self.neuron])
        return {
            "neuron": self.neuron,
            "value": activation,
            "hit": self.threshold is not None and abs(activation) >= self.threshold,
            "threshold": self.threshold,
        }


@dataclass(frozen=True, slots=True)
class Breakpoints:
    """Согласованный набор настроек для контрольных точек."""

    layers: frozenset[int] = frozenset()
    watch: Watch = Watch()
    delay: float = 0


def parse_breakpoints(message: Command, *, layers: int, neurons: int) -> Breakpoints:
    """Разбирает настройки одной команды, не затрагивая текущую паузу.

    Returns:
        Проверенные настройки.

    Raises:
        TypeError: Некорректная структура команды.
    """
    points = message.get("points", [])
    if not is_list(points):
        error_message = "Проверьте точки останова."
        raise TypeError(error_message)
    selected = frozenset(number(point, layers, minimum=1) for point in points)
    watch = _watch(message.get("watch", {}), layers=layers, neurons=neurons)
    delay = number(message.get("delay", 0), MAX_DELAY_MS) / 1000
    return Breakpoints(selected, watch, delay)


def _watch(watch: object, *, layers: int, neurons: int) -> Watch:
    if not is_command(watch):
        error_message = "Неверные настройки наблюдения."
        raise TypeError(error_message)
    threshold = _threshold(watch.get("threshold"))
    layer = number(watch.get("layer", 0), layers)
    neuron = number(watch.get("neuron", 0), neurons - 1)
    return Watch(layer, neuron, threshold)


def _threshold(limit: object) -> float | None:
    if limit is None:
        return None
    if is_number(limit) and 0 <= limit <= MAX_THRESHOLD:
        return limit
    error_message = "Порог должен быть числом от 0 до 100 000."
    raise ValueError(error_message)
