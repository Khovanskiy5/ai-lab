"""Тензорные операции на границе с динамическим API PyTorch."""

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:
    from collections.abc import Callable

    from llm_trace.numerics._torch import Linalg, Loss, Norm


def length(vector: Norm, *, dim: int | None = None) -> torch.Tensor:
    return vector.norm(dim=dim)


def decompose(
    matrix: torch.Tensor, *, backend: Linalg = torch.linalg
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    # Проекции нужны только вдоль направлений, представленных в образцах.
    full_matrices = False
    return backend.svd(matrix, full_matrices=full_matrices)


def tensor_call[**Signature](
    layer: Callable[Signature, object], /, *args: Signature.args, **kwargs: Signature.kwargs
) -> torch.Tensor:
    # Вызываем модуль целиком, не обходя его перехватчики через forward.
    output = layer(*args, **kwargs)
    if not isinstance(output, torch.Tensor):
        msg = "Ожидается слой с одним выходным тензором."
        raise TypeError(msg)
    return output


def backward(loss: Loss) -> None:
    loss.backward()
