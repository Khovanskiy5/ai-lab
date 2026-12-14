"""Единая конфигурация Uvicorn для локального запуска и интеграционных тестов."""

import socket
from contextlib import ExitStack, contextmanager
from threading import Thread
from typing import TYPE_CHECKING

from uvicorn import Config, Server

from trace_server.gateway import create_app
from trace_server.protocol import MAX_REQUEST_BYTES, PORT

if TYPE_CHECKING:
    from collections.abc import Generator

    from fastapi import FastAPI

HOST = "127.0.0.1"


def _server(app: FastAPI, port: int) -> Server:
    config = Config(
        app,
        host=HOST,
        port=port,
        ws="websockets-sansio",
        ws_max_size=MAX_REQUEST_BYTES,
        ws_per_message_deflate=False,
        proxy_headers=False,
        access_log=False,
        log_level="warning",
    )
    return Server(config)


def _stop(server: Server, thread: Thread) -> None:
    if not server.should_exit:
        server.should_exit = True
    thread.join()


@contextmanager
def background(app: FastAPI, *, port: int) -> Generator[int]:
    """Занимает порт до старта Nuxt и ждёт завершения Uvicorn при выходе.

    Yields:
        Номер локального порта, в том числе при автоматическом выборе.
    """
    with socket.create_server((HOST, port)) as listener, ExitStack() as cleanup:
        server = _server(app, port)
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        cleanup.callback(_stop, server, thread)
        yield listener.getsockname()[1]


def main() -> None:
    """Запускает API без Nuxt, с одним экземпляром модели."""
    _server(create_app(), PORT).run()


if __name__ == "__main__":
    main()
