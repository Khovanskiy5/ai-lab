"""Загрузка весов и токенизация."""

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from torch import Tensor, dtype, nn


class TokenizerFactory(Protocol):
    def from_pretrained(self, name: str, /, *, local_files_only: bool) -> object: ...


class ModelFactory(Protocol):
    @classmethod
    def from_pretrained(
        cls, name: str, /, *, local_files_only: bool, dtype: dtype, attn_implementation: str
    ) -> nn.Module: ...


class Rotary(Protocol):
    def apply_rotary_pos_emb(
        self, query: Tensor, key: Tensor, /, *, cos: Tensor, sin: Tensor
    ) -> tuple[Tensor, Tensor]: ...


class Encoding(Protocol):
    input_ids: Tensor


class Tokenizer(Protocol):
    eos_token_id: int
    all_special_ids: list[int]

    def __call__(self, prompt: str, *, return_tensors: str) -> Encoding: ...
    def __len__(self) -> int: ...
    def encode(self, text: str, *, add_special_tokens: bool) -> list[int]: ...
    def decode(
        self,
        ids: list[int],
        *,
        clean_up_tokenization_spaces: bool,
        skip_special_tokens: bool = False,
    ) -> str: ...
