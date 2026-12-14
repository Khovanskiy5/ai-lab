"""Совместный запуск Nuxt с горячей перезагрузкой и локальной модели."""

import argparse
import asyncio
import logging
import signal
import socket
import sys
from contextlib import AsyncExitStack
from pathlib import Path

from trace_server.gateway import create_app
from trace_server.protocol import ORIGIN, PORT, WEB_PORT
from trace_server.runtime import background

WEB = Path(__file__).resolve().parents[2] / "web"
logger = logging.getLogger(__name__)


class _Options(argparse.Namespace):
    no_open: bool = False


def _command() -> list[str]:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-open", action="store_true", help="Не открывать окно браузера")
    args = parser.parse_args(namespace=_Options())
    command = [
        str(WEB / "node_modules/.bin/nuxt"),
        "dev",
        "--host",
        "127.0.0.1",
        "--port",
        str(WEB_PORT),
        "--no-fork",
    ]
    if not args.no_open:
        command.append("--open")
    return command


async def _stop(nuxt: asyncio.subprocess.Process) -> None:
    if nuxt.returncode is not None:
        return
    nuxt.terminate()
    try:
        await asyncio.wait_for(nuxt.wait(), timeout=5)
    except TimeoutError:
        nuxt.kill()
        await nuxt.wait()


async def _run(command: list[str]) -> int:
    loop = asyncio.get_running_loop()
    async with AsyncExitStack() as cleanup:
        nuxt = await asyncio.create_subprocess_exec(*command, cwd=WEB)
        cleanup.push_async_callback(_stop, nuxt)
        waiter = asyncio.create_task(nuxt.wait())
        for event in (signal.SIGTERM, signal.SIGHUP):
            loop.add_signal_handler(event, waiter.cancel)
            cleanup.callback(loop.remove_signal_handler, event)
        return await waiter


def main() -> None:
    """Запускает Nuxt и останавливает модель при завершении интерфейса."""
    command = _command()
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", WEB_PORT)) == 0:
            message = f"Порт {ORIGIN} уже занят. Остановите предыдущий запуск."
            sys.exit(message)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with background(create_app(), port=PORT):
        logger.info("Модель готова. Интерфейс: %s · остановка: Ctrl+C", ORIGIN)
        try:
            sys.exit(asyncio.run(_run(command)))
        except KeyboardInterrupt, asyncio.CancelledError:
            return


if __name__ == "__main__":
    main()
