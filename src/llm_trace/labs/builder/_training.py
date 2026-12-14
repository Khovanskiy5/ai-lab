"""Оценки, шаги оптимизатора и срез поверхности потерь декодера."""

from dataclasses import dataclass, field, replace
from math import isfinite
from typing import TYPE_CHECKING, Literal

import torch

from llm_trace.labs.builder import _data
from llm_trace.labs.builder._decoder import Decoder
from llm_trace.labs.builder._validation import bounded_int, bounded_number
from llm_trace.numerics._tensor_ops import backward
from llm_trace.numerics._values import array

if TYPE_CHECKING:
    from collections.abc import Callable

    from llm_trace.labs.builder._decoder import Pass, Trace
    from llm_trace.numerics._values import Message, Payload

WEIGHT_DECAY = 0.01
MIN_RADIUS = 0.01
GRID_SIZE = 9
COMPARISON_STEPS = 10


def scalar(loss: torch.Tensor) -> float:
    error = loss.item()
    if not isfinite(error):
        msg = "Ошибка стала нечисловой. Уменьшите скорость и пересоберите модель."
        raise ValueError(msg)
    return error


@dataclass(eq=False)
class _TrainingState:
    config: _data.Config
    examples: _data.Examples
    generator: torch.Generator = field(init=False)
    model: Decoder = field(init=False)
    optimizer: torch.optim.Optimizer = field(init=False)

    def __post_init__(self) -> None:
        self.generator = torch.Generator().manual_seed(self.config.seed)
        vocab = len(self.examples.words)
        self.model = Decoder(self.config, vocab, generator=self.generator)
        optimizer = _data.OPTIMIZERS[self.config.optimizer]
        self.optimizer = optimizer(
            self.model.parameters(), lr=self.config.rate, weight_decay=WEIGHT_DECAY
        )

    def __getattr__(self, name: Literal["data"]) -> _data.Examples:
        # Сохраняем прежнее имя пакета для наблюдателей эксперимента.
        aliases = frozenset(("data",))
        if name not in aliases:
            raise AttributeError(name)
        return self.examples

    def _run_model(self, trace: Trace | None = None) -> Pass:
        return self._decode(self.model, self.examples, trace=trace)

    def _decode(
        self,
        model: Callable[[_data.Examples, torch.Generator, Trace | None], Pass],
        batch: _data.Examples,
        *,
        trace: Trace | None = None,
    ) -> Pass:
        # Вызываем сам модуль, чтобы PyTorch выполнил и зарегистрированные перехватчики.
        return model(batch, self.generator, trace)


class Trial(_TrainingState):
    def score(self) -> dict[str, float]:
        self.model.eval()
        with torch.no_grad():
            loss, logits, _ = self._run_model()
            return {
                "loss": scalar(loss),
                "correct": (logits.argmax(-1) == self.examples.labels).sum().item(),
            }

    def forward(self, trace: Trace | None = None) -> torch.Tensor:
        self.optimizer.zero_grad(set_to_none=True)
        self.model.train()
        loss, _, _ = self._run_model(trace)
        scalar(loss)
        return loss

    def advance(self) -> None:
        backward(self.forward())
        self.optimizer.step()

    def compare(self) -> list[Payload]:
        comparison: list[Payload] = []
        for name in _data.OPTIMIZERS:
            trial = Trial(replace(self.config, optimizer=name), self.examples)
            row: Payload = {"optimizer": name, "start": trial.score()["loss"]}
            trial.advance()
            row["first"] = trial.score()["loss"]
            for _ in range(COMPARISON_STEPS - 1):
                trial.advance()
            comparison.append({**row, **trial.score()})
        return comparison


@dataclass
class Surface:
    axis_x: int = 0
    axis_y: int = 1
    radius: float = 0.5

    def configure(self, message: Message, width: int) -> None:
        end = width - 1
        horizontal = bounded_int(message.get("axis_x"), "Координата X", low=0, high=end)
        vertical = bounded_int(message.get("axis_y"), "Координата Y", low=0, high=end)
        radius = bounded_number(message.get("radius"), "Радиус", low=MIN_RADIUS, high=2)
        if horizontal == vertical:
            msg = "Для сечения выберите две разные координаты."
            raise ValueError(msg)
        self.axis_x = horizontal
        self.axis_y = vertical
        self.radius = radius

    def calculate(
        self, hidden: torch.Tensor, scores: torch.Tensor, *, examples: _data.Examples
    ) -> Payload:
        # Последний слой линейный: при смещении двух весов меняется только один
        # столбец логитов. Это точный пересчёт, без мутации модели или её графа.
        offsets = torch.linspace(-self.radius, self.radius, GRID_SIZE)
        delta = self._delta(hidden, offsets)
        losses = _grid_losses(scores, delta, examples=examples)
        return {
            "axis_x": self.axis_x,
            "axis_y": self.axis_y,
            "radius": self.radius,
            "offsets": array(offsets),
            "losses": array(losses),
        }

    def _delta(self, hidden: torch.Tensor, offsets: torch.Tensor) -> torch.Tensor:
        dy, dx = torch.meshgrid(offsets.flip(0), offsets, indexing="ij")
        horizontal = dx[..., None] * hidden.select(1, self.axis_x)
        vertical = dy[..., None] * hidden.select(1, self.axis_y)
        return horizontal + vertical


def _grid_losses(
    scores: torch.Tensor, delta: torch.Tensor, *, examples: _data.Examples
) -> torch.Tensor:
    logits = scores.expand(GRID_SIZE, GRID_SIZE, -1, -1).clone()
    logits[..., examples.first] += delta
    labels = examples.labels.expand(GRID_SIZE, GRID_SIZE, -1)
    flat_scores = logits.flatten(0, 2)
    losses = torch.nn.functional.cross_entropy(flat_scores, labels.flatten(), reduction="none")
    return losses.view_as(labels).mean(-1)
