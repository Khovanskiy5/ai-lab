"""Ветви генерации, послойная линза и опыт с локальным KV-кэшем Qwen."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

import torch

from llm_trace.labs.generation._cache import cache_trial
from llm_trace.labs.generation._lens import race
from llm_trace.labs.generation._search import BEAM, MAX_PATH, generate, settings_for
from llm_trace.numerics._values import integer, is_list, numbers

if TYPE_CHECKING:
    from llm_trace.labs.generation._filters import Settings
    from llm_trace.labs.generation._search import Branch, Paths
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer

INSPECT, SAMPLE, CACHE = "inspect", "sample", "cache"
PATH = "path"


@dataclass(frozen=True)
class _Request:
    tracer: Tracer
    message: Message

    def validate(self) -> tuple[str, list[int]]:
        operation = self.message.get("operation", INSPECT)
        if not isinstance(operation, str) or operation not in {INSPECT, SAMPLE, BEAM, CACHE}:
            error = "Неизвестный режим генерации."
            raise ValueError(error)
        return operation, self._path(operation)

    def _path(self, operation: str) -> list[int]:
        path = self.message.get(PATH, [])
        if not is_list(path) or not self._valid_path(path):
            error = "Допустимо до 32 токенов продолжения, конец текста — только последним."
            raise ValueError(error)
        maximum = len(self.tracer.tokenizer) - 1
        tokens = [integer(token, maximum) for token in path]
        done = len(path) == MAX_PATH or self.tracer.tokenizer.eos_token_id in path
        if operation in {SAMPLE, BEAM} and done:
            error = "Ветвь завершена. Вернитесь к предыдущему токену."
            raise ValueError(error)
        return tokens

    def _valid_path(self, path: list[object]) -> bool:
        eos = self.tracer.tokenizer.eos_token_id
        return len(path) <= MAX_PATH and eos not in path[:-1]


def _describe(
    tracer: Tracer, paths: Paths, *, settings: Settings, branches: list[Branch]
) -> Payload:
    prefix, path = paths
    context = prefix + path
    done = tracer.tokenizer.eos_token_id in path or len(path) == MAX_PATH
    node: Payload = {
        PATH: path,
        "branches": branches,
        "tokens": [tracer.token(token) for token in context],
        "text": tracer.tokenizer.decode(context, clean_up_tokenization_spaces=False),
        "done": done,
        "settings": settings,
    }
    if not done:
        node.update(race(tracer, torch.tensor([context]), settings=settings))
    return node


def _branch(tracer: Tracer, message: Message, *, paths: Paths, operation: str) -> Payload:
    settings = settings_for(message)
    branches: list[Branch] = []
    if operation != INSPECT:
        branches = generate(tracer, message, paths=paths, settings=settings)
        paths = paths[0], branches[0][PATH]
    return _describe(tracer, paths, settings=settings, branches=branches)


def _cache(tracer: Tracer, message: Message, *, paths: Paths) -> Payload:
    prefix, path = paths
    context = prefix + path
    position = integer(message.get("position", 0), len(context) - 1)
    cache = cache_trial(tracer, torch.tensor([context]), position=position)
    return {PATH: path, "cache": cache}


@torch.inference_mode()
def generation_lab(tracer: Tracer, message: Message) -> Payload:
    """Восстанавливает узел по ID без состояния между запросами.

    Returns:
        Данные текущей ветви или опыт с KV в формате JSON.
    """
    operation, path = _Request(tracer, message).validate()
    prompt = message.get("prompt")
    prefix = numbers(tracer.encode(prompt)[0])
    if operation == CACHE:
        details = _cache(tracer, message, paths=(prefix, path))
    else:
        details = _branch(tracer, message, paths=(prefix, path), operation=operation)
    return {"operation": operation, "prompt": prompt, **details}
