"""Сохраняет три учебных запуска с локального сервера в отдельном сеансе."""

import gzip
import json
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import TypeAdapter
from websockets.sync.client import connect
from websockets.typing import Origin

if TYPE_CHECKING:
    from websockets.sync.client import ClientConnection

_DECODER = TypeAdapter(dict[str, object])
_EXAMPLES = ("add", "subtract", "multiply")
_LIMIT = 3
_TIMEOUT = 30
_DONE = "done"
_OUTPUT = "output"
_MODEL = "Qwen/Qwen2.5-0.5B"
_LAYERS = 24


def _receive(client: ClientConnection) -> dict[str, object]:
    return _DECODER.validate_json(client.recv(timeout=_TIMEOUT), strict=True)


def _record(client: ClientConnection, name: str) -> bytes:
    prompt = f"const {name} = (a, b) => a"
    command = {"action": "start", "prompt": prompt, "limit": _LIMIT, "delay": 0}
    client.send(json.dumps(command))
    events: list[dict[str, object]] = []
    while True:
        event = _receive(client)
        if event["type"] == _DONE:
            break
        if event["type"] not in {"input", "middle", "end", _OUTPUT}:
            message = "Запись прервана. Проверьте, свободна ли модель."
            raise RuntimeError(message)
        events.append(event)
    return _encode(events)


def _encode(events: list[dict[str, object]]) -> bytes:
    if sum(event["type"] == _OUTPUT for event in events) != _LIMIT:
        message = "Неполная запись примера."
        raise ValueError(message)
    payload = json.dumps(events, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return gzip.compress(payload.encode(), mtime=0)


def _capture() -> dict[str, bytes]:
    origin = Origin("http://127.0.0.1:3088")
    with connect("ws://127.0.0.1:8789/", origin=origin, proxy=None) as client:
        ready = _receive(client)
        if ready.get("model") != _MODEL or ready.get("layers") != _LAYERS:
            message = "Для демонстрации нужна Qwen2.5-0.5B."
            raise ValueError(message)
        return {name: _record(client, name) for name in _EXAMPLES}


def main() -> None:
    """Обновляет записи только после завершения всех трёх примеров."""
    records = _capture()
    directory = Path(__file__).resolve().parents[1] / "recordings"
    directory.mkdir(exist_ok=True)
    for name, payload in records.items():
        (directory / f"{name}.json.gz").write_bytes(payload)


if __name__ == "__main__":
    main()
