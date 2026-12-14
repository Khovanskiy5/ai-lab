"""Набор низкоуровневых операторов зависит от сборки PyTorch."""

from typing import TYPE_CHECKING, TypeGuard

import torch

if TYPE_CHECKING:
    from collections.abc import Callable


def _available(candidate: object) -> TypeGuard[Callable[..., torch.Tensor]]:
    return callable(candidate)


def resolve(name: str) -> Callable[..., torch.Tensor]:
    exports: dict[str, object] = torch.__dict__
    operator = exports.get(name)
    if not _available(operator):
        raise NotImplementedError(name)
    return operator
