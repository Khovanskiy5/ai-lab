"""Построчная запись параметров без передачи всей модели в браузер."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from llm_trace.labs.builder._validation import bounded_int, choice
from llm_trace.numerics._values import array

if TYPE_CHECKING:
    import torch

    from llm_trace.labs.builder._decoder import Decoder
    from llm_trace.numerics._values import Message, Payload


def _rows(parameter: torch.Tensor) -> torch.Tensor:
    return parameter.unsqueeze(0) if parameter.ndim == 1 else parameter


@dataclass(frozen=True)
class Selection:
    name: str
    index: int

    @classmethod
    def parse(cls, model: Decoder, message: Message) -> Selection:
        tensors = dict(model.named_parameters())
        name = choice(message.get("name"), tensors, error="Неизвестный тензор модели.")
        last = len(_rows(tensors[name])) - 1
        index = bounded_int(message.get("row"), "Строка", low=0, high=last)
        return cls(name, index)

    def read(self, tensor: torch.Tensor | None) -> list[object] | None:
        if tensor is None:
            return None
        return array(_rows(tensor.detach())[self.index])


@dataclass(frozen=True)
class Weights:
    previous: dict[str, torch.Tensor]
    gradients: dict[str, torch.Tensor | None]

    def report(self, model: Decoder, selection: Selection, *, reference: Decoder) -> Payload:
        name = selection.name
        current = model.get_parameter(name)
        return {
            "name": name,
            "row": selection.index,
            "after": selection.read(current),
            "before": selection.read(self.previous.get(name)),
            "gradient": selection.read(self.gradients[name]),
            "reference": selection.read(reference.get_parameter(name)),
        }
