"""Приложение FastAPI: общая локальная модель и независимые вкладки."""

import asyncio
from contextlib import ExitStack, suppress
from queue import Full, ShutDown
from threading import Lock
from typing import TYPE_CHECKING

import fastapi

from llm_trace.trace_model import Tracer
from trace_server.api.session import Session
from trace_server.protocol import ORIGIN, Channel

if TYPE_CHECKING:
    from collections.abc import Mapping

DISCONNECT = "websocket.disconnect"


def _payload(packet: Mapping[str, object]) -> object:
    return packet.get("text", packet.get("bytes"))


async def _read(channel: Channel) -> None:
    # При закрытии вкладки будим и поток, который ждёт команду на паузе.
    with ExitStack() as cleanup:
        cleanup.callback(channel.inbox.shutdown, immediate=True)
        while True:
            packet: Mapping[str, object] = await channel.socket.receive()
            if packet["type"] == DISCONNECT:
                return
            payload = _payload(packet)
            if not isinstance(payload, str | bytes):
                await channel.socket.close(code=fastapi.status.WS_1003_UNSUPPORTED_DATA)
                return
            try:
                channel.inbox.put_nowait(payload)
            except Full:
                await channel.socket.close(code=fastapi.status.WS_1013_TRY_AGAIN_LATER)
                return


class Gateway:
    """Владеет одной моделью и общей для её сеансов блокировкой."""

    def __init__(self, tracer: Tracer) -> None:
        """Регистрирует маршруты без запуска сервера."""
        self._tracer: Tracer = tracer
        self._lock: Lock = Lock()
        self.app: fastapi.FastAPI = fastapi.FastAPI(openapi_url=None)
        self.app.add_api_websocket_route("/", self._connect)
        self.app.add_api_route("/health", self._health, methods=["GET"])

    def _health(self) -> dict[str, bool]:
        return {"ready": True, "busy": self._lock.locked()}

    def _listen(self, channel: Channel) -> None:
        Session(channel, tracer=self._tracer, lock=self._lock).listen()

    async def _connect(self, socket: fastapi.WebSocket) -> None:
        if socket.headers.getlist("origin") != [ORIGIN]:
            await socket.close(code=fastapi.status.WS_1008_POLICY_VIOLATION)
            return
        await socket.accept()
        channel = Channel(socket, asyncio.get_running_loop())
        with suppress(fastapi.WebSocketDisconnect, ShutDown, ConnectionError):
            async with asyncio.TaskGroup() as group:
                group.create_task(_read(channel))
                group.create_task(asyncio.to_thread(self._listen, channel))


def create_app() -> fastapi.FastAPI:
    """Создаёт приложение в единственном процессе Uvicorn.

    Returns:
        Настроенное приложение с загруженной моделью.
    """
    return Gateway(Tracer()).app
