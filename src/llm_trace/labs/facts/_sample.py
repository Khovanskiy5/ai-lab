"""Разделение входов до поиска слоя и измерения ключей MLP."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from llm_trace.numerics._values import is_list, numbers

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.numerics._values import Message
    from llm_trace.trace_model import Tracer

MAX_EXAMPLES = 4
GROUPS = ("train", "checks", "controls")


@dataclass(frozen=True)
class Example:
    group: str
    prompt: str
    ids: Tensor


def _example(tracer: Tracer, prompt: object, *, group: str) -> Example:
    if not isinstance(prompt, str) or not prompt.strip():
        error = "Каждая формулировка должна быть строкой."
        raise ValueError(error)
    text = prompt.strip()
    return Example(group, text, tracer.encode(text))


def _group(tracer: Tracer, message: Message, *, name: str) -> list[Example]:
    prompts = message.get(name)
    minimum = 2 if name == GROUPS[0] else 1
    if not is_list(prompts) or not minimum <= len(prompts) <= MAX_EXAMPLES:
        error = "Нужны 2–4 учебные фразы, 1–4 проверочные и 1–4 посторонние."
        raise ValueError(error)
    return [_example(tracer, prompt, group=name) for prompt in prompts]


def examples(tracer: Tracer, message: Message) -> list[Example]:
    sample: list[Example] = []
    for name in GROUPS:
        sample.extend(_group(tracer, message, name=name))
    unique = {tuple(numbers(row.ids[0])) for row in sample}
    texts = {" ".join(row.prompt.casefold().split()) for row in sample}
    if min(len(unique), len(texts)) != len(sample):
        error = "Не повторяйте формулировки внутри групп или между ними."
        raise ValueError(error)
    return sample
