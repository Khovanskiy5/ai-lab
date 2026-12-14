"""Подготовка обучающих и проверочных пар и измерения на последних токенах."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import torch
from torch.nn.utils.rnn import pad_sequence

from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import hidden_state, is_list, numbers

if TYPE_CHECKING:
    from llm_trace.labs.context._study import Study
    from llm_trace.numerics._values import Inputs, Message, Output, Payload
    from llm_trace.qwen._blocks import Block

PAIR_SIZE = 2
PHRASE_TOKENS = 24


def _group(phrases: object, label: str, *, low: int, high: int) -> list[object]:
    if not is_list(phrases) or not low <= len(phrases) <= high:
        msg = f"{label}: укажите от {low} до {high} пар."
        raise ValueError(msg)
    return phrases


def _pair(texts: object) -> list[object]:
    if not is_list(texts) or len(texts) != PAIR_SIZE:
        msg = "В каждой паре нужны два текста: плюс и минус."
        raise ValueError(msg)
    return texts


def _encode(study: Study, text: object, *, seen: set[tuple[int, ...]]) -> torch.Tensor:
    sequence = study.encode(text, PHRASE_TOKENS)[0]
    identity = tuple(numbers(sequence))
    if identity in seen:
        msg = "Фразы в обучении и проверке не должны повторяться."
        raise ValueError(msg)
    seen.add(identity)
    return sequence


@dataclass(frozen=True)
class _Capture:
    ids: list[torch.Tensor]
    vectors: list[torch.Tensor] = field(default_factory=list)

    def __call__(self, _module: object, _inputs: Inputs, output: Output) -> None:
        hidden = hidden_state(output)
        for index, sequence in enumerate(self.ids):
            last = hidden[index, len(sequence) - 1]
            self.vectors.append(last.clone())


@dataclass(frozen=True)
class Pairs:
    texts: list[list[object]]
    ids: list[torch.Tensor]
    count: int

    @classmethod
    def read(cls, study: Study, message: Message) -> Pairs:
        train = _group(message.get("train"), "Обучение", low=2, high=5)
        test = _group(message.get("test"), "Проверка", low=1, high=3)
        seen: set[tuple[int, ...]] = set()
        pairs = cls([], [], len(train))
        for entry in train + test:
            pairs._add(study, entry, seen=seen)
        return pairs

    def differences(self, study: Study, block: Block) -> torch.Tensor:
        capture = _Capture(self.ids)
        # Дополнение справа не видно реальным позициям из-за причинной маски.
        with block.register_forward_hook(capture):
            batch = pad_sequence(self.ids, batch_first=True)
            study.tracer.model.model(batch, use_cache=False)
        vectors = torch.stack(capture.vectors).double()
        pairs = vectors.reshape(len(self.texts), PAIR_SIZE, -1)
        return pairs.select(1, 0) - pairs.select(1, 1)

    def rows(self, study: Study, differences: torch.Tensor, *, unit: torch.Tensor) -> list[Payload]:
        rows: list[Payload] = []
        for index, projection in enumerate(differences @ unit):
            gap = projection.item()
            norm = length(differences[index]).item()
            rows.append(
                {
                    **self._describe(study, index),
                    "gap": gap,
                    "cosine": gap / norm if norm else None,
                }
            )
        return rows

    def _add(self, study: Study, entry: object, *, seen: set[tuple[int, ...]]) -> None:
        pair = _pair(entry)
        for text in pair:
            sequence = _encode(study, text, seen=seen)
            self.ids.append(sequence)
        self.texts.append(pair)

    def _describe(self, study: Study, index: int) -> Payload:
        plus, minus = self.texts[index]
        first = PAIR_SIZE * index
        return {
            "plus": plus,
            "minus": minus,
            "end_plus": self._ending(study, first),
            "end_minus": self._ending(study, first + 1),
        }

    def _ending(self, study: Study, index: int) -> str:
        token = int(self.ids[index][-1].item())
        return study.tracer.token(token)
