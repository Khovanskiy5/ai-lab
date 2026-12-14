"""Граница WebSocket: декодирование команд и отправка событий."""

import asyncio
import json
from concurrent.futures import CancelledError
from dataclasses import dataclass, field
from queue import Empty, Queue
from typing import TYPE_CHECKING, TypeGuard

from pydantic import TypeAdapter
from websockets.typing import Origin

if TYPE_CHECKING:
    from fastapi import WebSocket

type Command = dict[str, object]
_DECODER = TypeAdapter(dict[str, object])
WEB_PORT = 3088
ORIGIN = Origin(f"http://127.0.0.1:{WEB_PORT}")
PORT = 8789
MAX_REQUEST_BYTES = 65_536
MAX_TOKENS = 32
QUEUE_SIZE = 32
SEND_TIMEOUT = 15


def is_command(payload: object) -> TypeGuard[Command]:
    """Проверяет объект JSON, где ключи по определению строковые.

    Returns:
        Признак словаря, а не списка или скаляра.
    """
    return isinstance(payload, dict)


class StoppedError(Exception):
    """Пользователь остановил расчёт на контрольной точке."""


@dataclass(slots=True)
class Channel:
    """Обмен с одной вкладкой."""

    socket: WebSocket
    loop: asyncio.AbstractEventLoop
    inbox: Queue[str | bytes] = field(default_factory=lambda: Queue(QUEUE_SIZE))

    def receive(self, timeout: float | None = None) -> Command:
        """Получает одну команду, не меняя состояние отладчика.

        Returns:
            Команда пользователя.

        Raises:
            ValueError: Неправильный JSON.
            TimeoutError: Во время паузы не поступило команды.
        """
        try:
            payload = self.inbox.get(timeout=timeout)
        except Empty as error:
            raise TimeoutError from error
        try:
            return _DECODER.validate_json(payload, strict=True)
        except ValueError as error:
            message = "Ожидается команда в формате JSON."
            raise ValueError(message) from error

    def send(self, event_type: str, **fields: object) -> None:
        """Передаёт событие в сетевой цикл до выполнения следующего хука.

        Raises:
            ConnectionError: Вкладка перестала принимать события.
        """
        event = {"type": event_type, **fields}
        payload = json.dumps(event, ensure_ascii=False, allow_nan=False)
        pending = asyncio.run_coroutine_threadsafe(self.socket.send_text(payload), self.loop)
        try:
            pending.result(timeout=SEND_TIMEOUT)
        except (CancelledError, RuntimeError, TimeoutError) as error:
            pending.cancel()
            raise ConnectionError from error
