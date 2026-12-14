"""Состояния модели и кэша."""

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from torch import Tensor


class Config(Protocol):
    num_attention_heads: int
    intermediate_size: int
    hidden_size: int
    vocab_size: int


class CacheLayer(Protocol):
    keys: Tensor


class Cache(Protocol):
    layers: Sequence[CacheLayer]

    def __iter__(self) -> Iterator[tuple[Tensor, Tensor, Tensor | None]]: ...
    def crop(self, size: int) -> None: ...


class Prediction(Protocol):
    logits: Tensor
    attentions: tuple[Tensor, ...] | None
    past_key_values: Cache | None


class Hidden(Protocol):
    last_hidden_state: Tensor
