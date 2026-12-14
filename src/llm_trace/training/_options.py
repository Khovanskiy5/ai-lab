"""Параметры посимвольной модели и изоляция генератора случайных чисел."""

from contextlib import contextmanager
from typing import TYPE_CHECKING, TypedDict

import torch

if TYPE_CHECKING:
    from collections.abc import Generator

    from llm_trace.numerics._values import Message

MIN_TEXT, MAX_TEXT = 4, 128
MIN_SYMBOLS, MAX_SYMBOLS = 2, 48
DEFAULT_WIDTH, DEFAULT_SEED = 16, 42
LEARNING_RATE, DEFAULT_DECAY = 0.01, 0.01
STEPS = 50


@contextmanager
def local_rng() -> Generator[None]:
    # Используем только генератор ЦП, как и при fork_rng с пустым списком устройств.
    state = torch.get_rng_state()
    try:
        yield
    finally:
        torch.set_rng_state(state)


class ModelOptions(TypedDict, total=False):
    width: int
    dropout: float
    decay: float
    seed: int


def validate_options(options: Message, allowed: frozenset[str]) -> None:
    unknown = options.keys() - allowed
    if unknown:
        msg = f"Неизвестный параметр обучения: {min(unknown)}."
        raise TypeError(msg)


def training_text(text: object) -> str:
    if (
        not isinstance(text, str)
        or not MIN_TEXT <= len(text) <= MAX_TEXT
        or not MIN_SYMBOLS <= len(set(text)) <= MAX_SYMBOLS
    ):
        msg = "Нужно 4–128 символов, из них от 2 до 48 разных."
        raise ValueError(msg)
    return text


class Variant(TypedDict, total=False):
    width: int
    dropout: float
    decay: float
    count: int
    patience: int | None
