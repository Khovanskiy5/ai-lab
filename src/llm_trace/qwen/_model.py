"""Параметры прямого прохода и прогноз."""

from typing import TYPE_CHECKING, Protocol, TypedDict, Unpack

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from torch import Tensor

    from llm_trace.qwen._blocks import Block, Projection
    from llm_trace.qwen._state import Cache, Config, Hidden, Prediction


class Decoder(Protocol):
    embed_tokens: Projection
    layers: Sequence[Block]

    def __call__(
        self, ids: Tensor | None = None, *, inputs_embeds: Tensor | None = None, use_cache: bool
    ) -> Hidden: ...
    def norm(self, states: Tensor) -> Tensor: ...


class ForwardOptions(TypedDict, total=False):
    use_cache: bool
    logits_to_keep: int
    output_attentions: bool
    past_key_values: Cache


class Model(Protocol):
    model: Decoder
    lm_head: Projection
    config: Config

    def __call__(self, ids: Tensor, **options: Unpack[ForwardOptions]) -> Prediction: ...
    def named_parameters(self) -> Iterable[tuple[str, Tensor]]: ...
