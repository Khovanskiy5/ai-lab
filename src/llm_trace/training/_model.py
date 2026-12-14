"""Входная последовательность и причинный блок посимвольного трансформера."""

from dataclasses import dataclass

import torch

from llm_trace.numerics._tensor_ops import tensor_call
from llm_trace.training import _options as config
from llm_trace.training._dataset import encode


def next_symbol_loss(scores: torch.Tensor, ids: torch.Tensor) -> torch.Tensor:
    targets = ids[..., 1:].reshape(-1)
    return torch.nn.functional.cross_entropy(scores.flatten(0, 1), targets)


class _CharacterInput(torch.nn.Module):
    def __init__(self, text: str) -> None:
        super().__init__()
        self.text: str = text
        self.alphabet: list[str] = sorted(set(text))
        self.ids: torch.Tensor = encode([text], self.alphabet)


class CausalEncoder(_CharacterInput):
    def __init__(self, text: str, width: int, *, dropout: float) -> None:
        super().__init__(text)
        self.tokens: torch.nn.Embedding = torch.nn.Embedding(len(self.alphabet), width)
        self.positions: torch.nn.Embedding = torch.nn.Embedding(config.MAX_TEXT, width)
        self.block: torch.nn.TransformerEncoderLayer = torch.nn.TransformerEncoderLayer(
            width, 2, 2 * width, dropout=dropout, batch_first=True, norm_first=True
        )

    def _encode_context(self, ids: torch.Tensor) -> torch.Tensor:
        length = ids.size(1)
        tokens = tensor_call(self.tokens, ids)
        embeddings = tokens + tensor_call(self.positions, torch.arange(length))
        mask = torch.ones(length, length, dtype=torch.bool).triu(1)
        return tensor_call(self.block, embeddings, src_mask=mask)


@dataclass(frozen=True)
class SymbolForecast:
    """Вероятности символов в одной позиции и индекс ожидаемого символа."""

    probabilities: torch.Tensor
    expected: torch.Tensor

    @classmethod
    def from_scores(
        cls, scores: torch.Tensor, ids: torch.Tensor, *, position: int
    ) -> SymbolForecast:
        probabilities = scores[position - 1].softmax(-1)
        return cls(probabilities, ids[position])

    @property
    def leader(self) -> int:
        return int(self.probabilities.argmax().item())

    @property
    def correct(self) -> float:
        return self.probabilities[self.expected].item()
