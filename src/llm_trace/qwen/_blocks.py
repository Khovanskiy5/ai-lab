"""Операции слоя трансформера."""

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from torch import Tensor, nn
    from torch.utils.hooks import RemovableHandle


class Projection(Protocol):
    weight: Tensor

    def __call__(self, states: Tensor) -> Tensor: ...


class Attention(Protocol):
    head_dim: int
    q_proj: nn.Linear
    k_proj: nn.Linear
    v_proj: nn.Linear
    o_proj: nn.Linear

    def register_forward_hook(self, _hook: object, /, *, with_kwargs: bool) -> RemovableHandle: ...


class Mlp(Protocol):
    down_proj: nn.Linear

    def register_forward_hook(self, _hook: object, /) -> RemovableHandle: ...


class Block(Protocol):
    mlp: Mlp
    self_attn: Attention
    input_layernorm: nn.Module
    post_attention_layernorm: nn.Module

    def register_forward_pre_hook(self, _hook: object, /) -> RemovableHandle: ...
    def register_forward_hook(self, _hook: object, /) -> RemovableHandle: ...
