"""Сбор активаций перед выходной проекцией MLP без позиций заполнения."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import torch
from torch.nn.utils.rnn import pad_sequence

from llm_trace import trace_model
from llm_trace.numerics._values import is_list, numbers

if TYPE_CHECKING:
    from llm_trace.numerics._values import Inputs

MIN_ROWS, MAX_ROWS, MAX_TOKENS = 2, 12, 192
ROW_LIMIT = 32
BATCH_SIZE = 4
type TokenRows = list[list[str]]


def encode(tracer: trace_model.Tracer, text: object, *, limit: int) -> torch.Tensor:
    ids = tracer.encode(text)
    if not 1 <= ids.size(1) <= limit:
        msg = f"В этом опыте в одной фразе допустимо от 1 до {limit} токенов."
        raise ValueError(msg)
    return ids


def _rows(tracer: trace_model.Tracer, texts: object) -> list[torch.Tensor]:
    if not is_list(texts) or not MIN_ROWS <= len(texts) <= MAX_ROWS:
        msg = "Введите от 2 до 12 фраз, каждую с новой строки."
        raise ValueError(msg)
    rows = [encode(tracer, text, limit=ROW_LIMIT)[0] for text in texts]
    if sum(map(len, rows)) > MAX_TOKENS:
        msg = "Сократите выборку до 192 токенов."
        raise ValueError(msg)
    return rows


@dataclass(frozen=True)
class _Capture:
    rows: list[torch.Tensor]
    samples: list[torch.Tensor] = field(default_factory=list)

    def __call__(self, _module: object, args: Inputs) -> None:
        for index, row in enumerate(self.rows):
            activation = args[0][index, : len(row)]
            self.samples.append(activation.detach().clone())


@dataclass(frozen=True)
class Projection:
    tracer: trace_model.Tracer
    layer: int

    @property
    def module(self) -> torch.nn.Linear:
        block = self.tracer.blocks[self.layer - 1]
        return block.mlp.down_proj

    def sample(self, texts: object) -> tuple[torch.Tensor, TokenRows]:
        rows = _rows(self.tracer, texts)
        tokens = [self._tokens(row) for row in rows]
        samples: list[torch.Tensor] = []
        for offset in range(0, len(rows), BATCH_SIZE):
            group = rows[offset : offset + BATCH_SIZE]
            samples.extend(self._group(group))
        return torch.cat(samples), tokens

    def capture(self, ids: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        capture = _Capture([ids[0]])
        with self.module.register_forward_pre_hook(capture):
            base = trace_model.logits(self.tracer, ids)[0]
        return base, capture.samples[0]

    def _tokens(self, row: torch.Tensor) -> list[str]:
        return [self.tracer.token(token) for token in numbers(row)]

    def _group(self, rows: list[torch.Tensor]) -> list[torch.Tensor]:
        # Заполнение справа не видно предыдущим позициям причинной модели.
        capture = _Capture(rows)
        batch = pad_sequence(rows, batch_first=True)
        with self.module.register_forward_pre_hook(capture):
            self.tracer.model.model(batch, use_cache=False)
        return capture.samples
