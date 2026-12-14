"""Измерение вклада одного веса выходной проекции MLP."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from llm_trace import trace_model
from llm_trace.numerics._values import integer, is_number

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.numerics._values import Inputs, Message, Payload
    from llm_trace.qwen._blocks import Block

MAX_FACTOR = 10


@dataclass
class _Capture:
    activation: Tensor = field(init=False)
    projected: Tensor = field(init=False)

    def __call__(self, _module: object, inputs: Inputs, output: Tensor) -> None:
        self.activation = inputs[0][0, -1].clone()
        self.projected = output[0, -1].clone()


@dataclass
class _Weight:
    row: int
    column: int
    weight: float
    factor: float
    changed: float = 0

    def __call__(self, _module: object, inputs: Inputs, output: Tensor) -> Tensor:
        # Подменяем слагаемое на всех позициях, не меняя сами веса.
        altered = output.clone()
        delta = self.weight * self.factor - self.weight
        activation = inputs[0][..., self.column]
        altered[..., self.row] += activation * delta
        self.changed = altered[0, -1, self.row].item()
        return altered

    def describe(self, capture: _Capture) -> Payload:
        return {
            "row": self.row,
            "column": self.column,
            "weight": self.weight,
            "factor": self.factor,
            "activation": capture.activation[self.column].item(),
            "original": capture.projected[self.row].item(),
            "changed": self.changed,
        }


def _coordinates(weight: Tensor, activation: Tensor, *, message: Message) -> tuple[int, int]:
    if message.get("automatic", True):
        # Большое локальное слагаемое, не обязательно самый влиятельный вес для прогноза.
        contributions = (weight * activation).abs()
        index = int(contributions.argmax().item())
        return divmod(index, weight.size(1))
    row = integer(message.get("row"), weight.size(0) - 1)
    column = integer(message.get("column"), weight.size(1) - 1)
    return row, column


def _weight(weight: Tensor, activation: Tensor, *, message: Message) -> _Weight:
    row, column = _coordinates(weight, activation, message=message)
    factor = message.get("factor", 0)
    if not is_number(factor) or not -MAX_FACTOR <= factor <= MAX_FACTOR:
        msg = "Множитель должен быть от −10 до 10."
        raise ValueError(msg)
    return _Weight(row, column, weight[row, column].item(), factor)


def weight_trial(
    tracer: trace_model.Tracer, ids: Tensor, *, block: Block, message: Message
) -> Payload:
    """Заменяет вклад одного веса в выход MLP.

    Returns:
        Значения проекции и прогнозы до и после замены.
    """
    capture = _Capture()
    with block.mlp.down_proj.register_forward_hook(capture):
        base = trace_model.logits(tracer, ids)[0].softmax(-1)
    change = _weight(block.mlp.down_proj.weight, capture.activation, message=message)
    with block.mlp.down_proj.register_forward_hook(change):
        altered = trace_model.logits(tracer, ids)[0].softmax(-1)
    target = int(base.argmax().item())
    return {
        **change.describe(capture),
        "target": tracer.token(target),
        "leader": tracer.token(int(altered.argmax().item())),
        "before": base[target].item(),
        "after": altered[target].item(),
    }
