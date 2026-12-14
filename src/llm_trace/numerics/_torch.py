"""Статические контракты динамических методов PyTorch."""

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from torch import Tensor


class Norm(Protocol):
    def norm(self, *, dim: int | None = None) -> Tensor: ...


class Linalg(Protocol):
    def svd(self, matrix: Tensor, *, full_matrices: bool) -> tuple[Tensor, Tensor, Tensor]: ...


class Loss(Protocol):
    def backward(self) -> None: ...


class Array(Protocol):
    def tolist(self) -> object: ...
