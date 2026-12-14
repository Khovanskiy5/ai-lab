"""Команды одной вкладки и блокировка на время вычислений."""

from contextlib import ExitStack
from typing import TYPE_CHECKING

from llm_trace.experiments import inventory
from llm_trace.trace_model import MODEL
from trace_server.actions import Action
from trace_server.api.studies import Studies
from trace_server.debugger.control import Controller
from trace_server.debugger.execution import Execution
from trace_server.protocol import StoppedError

if TYPE_CHECKING:
    from threading import Lock

    from llm_trace.trace_model import Tracer
    from trace_server.protocol import Channel, Command


class Session:
    """Сохраняет запись и учебные модели одной вкладки между запросами."""

    def __init__(self, channel: Channel, *, tracer: Tracer, lock: Lock) -> None:
        """Отправляет возможности локальной модели при подключении."""
        self._lock: Lock = lock
        self._control: Controller = Controller(channel, tracer=tracer)
        self._studies: Studies = Studies(tracer)
        self._channel: Channel = channel
        config = tracer.model.config
        channel.send(
            "ready",
            model=MODEL,
            layers=self._control.count,
            heads=self._control.heads,
            width=config.hidden_size,
            neurons=config.intermediate_size,
            vocab=config.vocab_size,
            inventory=inventory(tracer.model),
            live_overfit=True,
            live_geometry=True,
            live_studies=True,
        )

    def listen(self) -> None:
        """Отменённый или некорректный опыт не закрывает подключение."""
        while True:
            try:
                self._dispatch(self._channel.receive())
            except StoppedError:
                self._channel.send("done", reason="stop")
            except (TypeError, ValueError) as error:
                self._channel.send("error", message=str(error))

    def _dispatch(self, message: Command) -> None:
        action = message.get("action")
        if action == Action.INSPECT:
            self._control.inspect(message)
        elif action == Action.PIN:
            self._control.recording.pin()
        elif isinstance(action, str) and action in {Action.START, Action.LAB}:
            self._compute(message)

    def _compute(self, message: Command) -> None:
        if not self._lock.acquire(blocking=False):
            self._channel.send(
                "error", message="Модель занята в другой вкладке. Завершите тот запуск."
            )
            return
        with ExitStack() as cleanup:
            cleanup.callback(self._lock.release)
            if message["action"] == Action.LAB:
                response = self._studies.run(message)
                event, fields = "lab", {"kind": message.get("kind"), "data": response}
            else:
                reason = Execution(self._control).run(message)
                event, fields = "done", {"reason": reason}
        self._channel.send(event, **fields)
