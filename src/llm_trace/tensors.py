"""Публичные типы и проверки тензоров для обработчиков модели."""

from typing import TYPE_CHECKING

from llm_trace.numerics import _arrays, _tensor_ops, _values

if TYPE_CHECKING:
    from llm_trace.qwen import _blocks

type Block = _blocks.Block

array = _arrays.array
numbers = _arrays.numbers
length = _tensor_ops.length
is_number = _values.is_number
is_list = _arrays.is_list
