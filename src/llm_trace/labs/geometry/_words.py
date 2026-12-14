"""Токенизация слов и поиск соседей в таблице эмбеддингов."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, TypedDict

import torch
from torch.nn.functional import normalize

from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import is_list, numbers

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload
    from llm_trace.trace_model import Tracer

MAX_WORDS, OPERANDS, MAX_CHARS = 4, 3, 60
MIN_NORM = 1e-12
NEIGHBORS = 8


class Part(TypedDict):
    text: str
    tokens: list[str]
    ids: list[int]


def _part(tracer: Tracer, word: object) -> Part:
    text = word if isinstance(word, str) else ""
    if not text.strip() or len(text) > MAX_CHARS:
        msg = "Каждое поле должно содержать от 1 до 60 символов."
        raise ValueError(msg)
    ids = numbers(tracer.encode(text)[0])
    tokens = [tracer.token(token) for token in ids]
    return Part(text=text, tokens=tokens, ids=ids)


def tokenize(tracer: Tracer, message: Message, *, arithmetic: bool = False) -> list[Part]:
    """Разбивает слова на токены.

    Returns:
        Тексты, подписи и идентификаторы.

    Raises:
        ValueError: Неверное число слов или длина поля.
    """
    words = message.get("words")
    allowed = (OPERANDS,) if arithmetic else range(1, MAX_WORDS + 1)
    if not is_list(words) or len(words) not in allowed:
        msg = "Укажите три слова для арифметики или от одного до четырёх кандидатов."
        raise ValueError(msg)
    return [_part(tracer, word) for word in words]


@dataclass(frozen=True)
class Embeddings:
    tracer: Tracer
    parts: list[Part]

    @property
    def table(self) -> torch.Tensor:
        decoder = self.tracer.model.model
        return decoder.embed_tokens.weight

    def vectors(self) -> torch.Tensor:
        table = self.table
        operands = [table[part["ids"]].mean(0) for part in self.parts]
        return torch.stack(operands)

    def closest(self, vector: torch.Tensor) -> list[Payload]:
        similarities = self._similarities(vector)
        original = {token for part in self.parts for token in part["ids"]}
        nearest = similarities.topk(NEIGHBORS + len(original)).indices
        return [
            {
                "token": self.tracer.token(token),
                "id": token,
                "score": similarities[token].item(),
                "source": token in original,
            }
            for token in numbers(nearest)
        ]

    def _similarities(self, vector: torch.Tensor) -> torch.Tensor:
        table = self.table
        # Делим уже вычисленные скалярные произведения, не копируем таблицу весов.
        products = table @ normalize(vector, dim=0)
        similarities = products / length(table, dim=1).clamp_min(MIN_NORM)
        size = min(len(self.tracer.tokenizer), len(table))
        similarities[size:].fill_(-torch.inf)
        similarities[self.tracer.tokenizer.all_special_ids] = -torch.inf
        return similarities
