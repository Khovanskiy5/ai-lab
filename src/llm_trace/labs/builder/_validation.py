"""Проверки полей команд учебного конструктора."""

from typing import TYPE_CHECKING, TypeGuard

from llm_trace.numerics._values import is_number

if TYPE_CHECKING:
    from collections.abc import Container

    from llm_trace.numerics._values import Message


def _is_dict(candidate: object) -> TypeGuard[dict[object, object]]:
    return isinstance(candidate, dict)


def is_message(candidate: object) -> TypeGuard[Message]:
    return _is_dict(candidate) and all(isinstance(key, str) for key in candidate)


def bounded_int(number: object, name: str, *, low: int, high: int) -> int:
    # Проверка числа исключает логические значения и подклассы int.
    msg = f"{name}: нужно целое число от {low} до {high}."
    if not is_number(number) or not isinstance(number, int):
        raise ValueError(msg)
    if not low <= number <= high:
        raise ValueError(msg)
    return number


def bounded_number(number: object, name: str, *, low: float, high: float) -> float:
    if not is_number(number) or not low <= number <= high:
        msg = f"{name}: нужно число от {low} до {high}."
        raise ValueError(msg)
    return number


def choice(name: object, options: Container[str], *, error: str) -> str:
    if not isinstance(name, str) or name not in options:
        raise ValueError(error)
    return name
