"""Преобразование одномерных индексов и многомерных тензоров в списки."""

from typing import TYPE_CHECKING, TypeGuard

if TYPE_CHECKING:
    from llm_trace.numerics._torch import Array


def is_list(payload: object) -> TypeGuard[list[object]]:
    return isinstance(payload, list)


def is_integer(candidate: object) -> TypeGuard[int]:
    return isinstance(candidate, int) and not isinstance(candidate, bool)


def _integer_list(payload: object) -> TypeGuard[list[int]]:
    return is_list(payload) and all(is_integer(index) for index in payload)


def numbers(row: Array) -> list[int]:
    entries = row.tolist()
    if not _integer_list(entries):
        error = "Ожидается одномерный тензор целых чисел."
        raise TypeError(error)
    return entries


def array(tensor: Array) -> list[object]:
    entries: object = tensor.tolist()
    if not is_list(entries):
        error = "У тензора нет оси для выгрузки."
        raise TypeError(error)
    return entries
