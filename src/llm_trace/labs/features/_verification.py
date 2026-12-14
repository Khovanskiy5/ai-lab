"""Проверка гипотезы на новых парах фраз без подбора признака по их активациям."""

from itertools import accumulate
from typing import TYPE_CHECKING

from llm_trace.numerics._values import is_list

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from torch import Tensor

    from llm_trace.labs.features._sample import Projection
    from llm_trace.numerics._values import Message, Payload

MAX_PAIRS = 6


def _pair(line: object) -> tuple[str, str]:
    if not isinstance(line, str) or line.count("|") != 1:
        msg = "Разделите две фразы в каждой проверочной паре знаком |."
        raise ValueError(msg)
    left, right = line.split("|")
    return left.strip(), right.strip()


def _phrases(message: Message) -> list[str]:
    checks = message.get("checks", [])
    if not is_list(checks) or len(checks) > MAX_PAIRS:
        msg = "Для проверки допустимо до шести пар фраз."
        raise ValueError(msg)
    phrases = [text for line in checks for text in _pair(line)]
    _validate(phrases, message)
    return phrases


def _validate(phrases: list[str], message: Message) -> None:
    corpus = message.get("texts")
    if not is_list(corpus):
        msg = "Для проверки нужна основная выборка."
        raise ValueError(msg)
    known = {str(text).strip() for text in corpus}
    known.add(str(message["prompt"]).strip())
    repeated = len(set(phrases)) != len(phrases)
    if repeated or known.intersection(phrases):
        msg = "Проверочные фразы не должны повторяться или совпадать с выборкой и прогнозом."
        raise ValueError(msg)


def verify(
    projection: Projection,
    message: Message,
    *,
    index: int,
    encode: Callable[[Tensor], Tensor] | None = None,
) -> list[Payload]:
    phrases = _phrases(message)
    if not phrases:
        return []
    sample, tokens = projection.sample(phrases)
    ends = accumulate(map(len, tokens))
    if encode is not None:
        sample = encode(sample)
    activations = sample.select(1, index)
    return _entries(zip(phrases, tokens, ends, strict=True), activations)


type Row = tuple[str, list[str], int]


def _entries(rows: Iterable[Row], activations: Tensor) -> list[Payload]:
    checks: list[Payload] = []
    for text, tokens, end in rows:
        magnitude = activations[end - 1].item()
        checks.append({"text": text, "token": tokens[-1], "activation": magnitude})
    return checks
