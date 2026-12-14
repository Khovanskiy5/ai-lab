"""Проверки входных значений и выгрузка данных тензоров."""

from typing import TYPE_CHECKING, TypeGuard

from llm_trace.numerics import _arrays

if TYPE_CHECKING:
    from collections.abc import Mapping

    from torch import Tensor

array = _arrays.array
numbers = _arrays.numbers
is_list = _arrays.is_list

type Message = Mapping[str, object]
type Payload = dict[str, object]
type Inputs = tuple[Tensor, ...]
type Output = Tensor | tuple[Tensor, ...]


def is_number(candidate: object) -> TypeGuard[int | float]:
    return _arrays.is_integer(candidate) or isinstance(candidate, float)


def integer(candidate: object, maximum: int, *, minimum: int = 0) -> int:
    if not _arrays.is_integer(candidate) or not minimum <= candidate <= maximum:
        error = f"Ожидается целое число от {minimum} до {maximum}."
        raise ValueError(error)
    return candidate


def hidden_state(output: Output) -> Tensor:
    return output[0] if isinstance(output, tuple) else output


def replace_state(output: Output, hidden: Tensor) -> Output:
    return (hidden, *output[1:]) if isinstance(output, tuple) else hidden
