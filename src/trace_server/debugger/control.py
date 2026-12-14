"""Точки останова и команды внутри прямого прохода."""

from dataclasses import dataclass, field
from time import monotonic
from typing import TYPE_CHECKING

from llm_trace.experiments import integer as number
from llm_trace.inspection import Recording
from llm_trace.tensors import is_number
from trace_server.actions import END, Action
from trace_server.debugger.breakpoints import Breakpoints, parse_breakpoints
from trace_server.protocol import MAX_TOKENS, StoppedError

if TYPE_CHECKING:
    from llm_trace.trace_model import Tracer
    from trace_server.protocol import Channel, Command

MAX_EDIT = 100


def _next(channel: Channel, deadline: float | None) -> Command | None:
    timeout = None if deadline is None else max(0, deadline - monotonic())
    try:
        command = channel.receive(timeout)
    except TimeoutError:
        return None
    if command.get("action") == Action.STOP:
        raise StoppedError
    return command


def _deadline(phase: str, delay: float) -> float:
    if phase == END:
        return monotonic() + delay
    return monotonic()


@dataclass(slots=True)
class Controller:
    """Координирует паузы и инспекцию текущей записи."""

    channel: Channel
    tracer: Tracer
    recording: Recording = field(default_factory=Recording, init=False)
    settings: Breakpoints = field(default_factory=Breakpoints, init=False)
    mode: str = field(default=Action.CONTINUE, init=False)
    edit: tuple[int, float] | None = field(default=None, init=False)
    count: int = field(init=False)
    heads: int = field(init=False)

    def __post_init__(self) -> None:
        """Берёт границы индексов из загруженной модели."""
        self.count = len(self.tracer.blocks)
        self.heads = self.tracer.model.config.num_attention_heads

    def inspect(self, message: Command) -> None:
        """Отправляет выбранный снимок по идентификатору запроса."""
        offset = number(message.get("offset"), MAX_TOKENS - 1)
        layer = number(message.get("layer"), self.count, minimum=1)
        head = number(message.get("head"), self.heads, minimum=1)
        self.channel.send(
            "snapshot",
            request=message.get("request"),
            data=self.recording.inspect(offset, layer, head=head - 1),
        )

    def configure(self, message: Command) -> None:
        """Применяет настройки только после проверки всех полей."""
        neurons = self.tracer.model.config.intermediate_size
        self.settings = parse_breakpoints(message, layers=self.count, neurons=neurons)

    def checkpoint(self, layer: int, *, phase: str, hit: bool = False) -> None:
        """Ожидает команду внутри хука, до выполнения следующей операции."""
        deadline: float | None = _deadline(phase, self.settings.delay)
        if hit or self._should_pause(layer, is_end=phase == END):
            self.channel.send("paused", layer=layer, phase=phase, hit=hit)
            deadline = None
        while True:
            command = _next(self.channel, deadline)
            if command is None:
                return
            if deadline is None and self._resume(command, is_end=phase == END):
                return
            deadline = self._update(command, deadline, layer=layer, phase=phase)

    def _update(
        self, command: Command, deadline: float | None, *, layer: int, phase: str
    ) -> float | None:
        action = command.get("action")
        if action == Action.INSPECT:
            self.inspect(command)
        if action == Action.CONFIGURE:
            self.configure(command)
            if deadline is not None:
                return _deadline(phase, self.settings.delay)
        if action == Action.PAUSE and deadline is not None:
            self.channel.send("paused", layer=layer, phase=phase)
            return None
        return deadline

    def _should_pause(self, layer: int, *, is_end: bool) -> bool:
        if self.mode == Action.STEP:
            return True
        if not is_end:
            return False
        return (
            self.mode == Action.LAYER
            or layer in self.settings.layers
            or (self.mode == Action.NEXT_PIECE and layer == self.count)
        )

    def _resume(self, command: Command, *, is_end: bool) -> bool:
        action = command.get("action")
        if action == Action.EDIT and not is_end:
            neuron = number(
                command.get("neuron"),
                self.tracer.model.config.intermediate_size - 1,
            )
            activation = command.get("value")
            if not is_number(activation) or not -MAX_EDIT <= activation <= MAX_EDIT:
                error_message = "Значение активации должно быть от −100 до 100."
                raise ValueError(error_message)
            self.edit = (neuron, activation)
            action = Action.STEP
        if not isinstance(action, str) or action not in {
            Action.STEP,
            Action.LAYER,
            Action.NEXT_PIECE,
            Action.CONTINUE,
        }:
            return False
        self.mode = action
        self.channel.send("running")
        return True
