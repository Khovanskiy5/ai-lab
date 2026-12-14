"""Состояние эксперимента и переходы между фазами обучения."""

from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, final

import torch

from llm_trace.labs.builder._metrics import Snapshot, describe, predictions
from llm_trace.labs.builder._rules import batches
from llm_trace.labs.builder._training import Surface, Trial, scalar
from llm_trace.numerics._tensor_ops import backward

if TYPE_CHECKING:
    from llm_trace.labs.builder._data import Config
    from llm_trace.labs.builder._decoder import Trace
    from llm_trace.numerics._values import Payload

BUILT, FORWARD, BACKWARD, UPDATED = "built", "forward", "backward", "updated"


@dataclass
class _Views:
    snapshot: Snapshot
    history: list[float] = field(default_factory=list)
    phase: str = BUILT
    surface: Surface = field(default_factory=Surface)
    comparison: list[Payload] | None = None


@final
class Experiment(Trial):
    def __init__(self, config: Config, examples: object) -> None:
        train, test = batches(config, examples)
        self._test = test
        super().__init__(config, train)
        self._loss: torch.Tensor | None = None
        self._training_loss: float | None = None
        self._trace: Trace = []
        self._stages: list[Payload] = []
        self.views = _Views(Snapshot.capture(self.model, self.examples.first))
        self._evaluate()

    def start(self, steps: int = 1) -> None:
        if self.views.phase not in {BUILT, UPDATED}:
            msg = "Сначала завершите текущий шаг."
            raise ValueError(msg)
        if len(self.views.history) - 1 + steps > self.config.limit:
            msg = "Превышен предел шагов. Соберите модель заново."
            raise ValueError(msg)
        # В серии сохраняем кривую целиком, а подробную запись — только для конца.
        for _ in range(steps - 1):
            self.advance()
            self.views.phase = UPDATED
            self._evaluate()
        self._trace = []
        self._loss = self.forward(self._trace)
        self._training_loss = scalar(self._loss)
        self.views.phase = FORWARD
        self._stages = describe(self._trace, self.examples.last[0])
        self.views.snapshot = Snapshot.capture(self.model, self.examples.first)

    def backward(self) -> None:
        if self.views.phase != FORWARD or self._loss is None:
            msg = "Сначала выполните прямой проход."
            raise ValueError(msg)
        backward(self._loss)
        self.views.phase = BACKWARD
        self._stages = describe(self._trace, self.examples.last[0])
        self._trace.clear()
        self._loss = None
        self.views.snapshot = Snapshot.capture(self.model, self.examples.first)

    def update(self) -> None:
        if self.views.phase != BACKWARD:
            msg = "Сначала вычислите градиенты."
            raise ValueError(msg)
        previous: dict[str, torch.Tensor] = {}
        for name, weight in self.model.named_parameters():
            previous[name] = weight.detach().clone()
        self.optimizer.step()
        self.views.phase = UPDATED
        self.views.snapshot = Snapshot.capture(self.model, self.examples.first, previous=previous)
        self._evaluate()

    @torch.no_grad()
    def report(self) -> Payload:
        count = sum(weight.numel() for weight in self.model.parameters())
        return {
            "phase": self.views.phase,
            "steps": len(self.views.history) - 1,
            "limit": self.config.limit,
            "config": asdict(self.config),
            "examples": list(self.examples.lines),
            "vocab": len(self.examples.words),
            "parameters": count,
            "weight_bytes": count * self.model.output.weight.element_size(),
            "history": list(self.views.history),
            "training_loss": self._training_loss,
            "predictions": predictions(self.logits, self.examples),
            "stages": self._stages,
            "tensors": self.views.snapshot.metrics,
            "probe": self.views.snapshot.probe,
            "surface": self.views.surface.calculate(
                self.hidden, self.logits, examples=self.examples
            ),
            "comparison": self.views.comparison,
            "test": self._test.report() if self._test else None,
        }

    @torch.no_grad()
    def _evaluate(self) -> None:
        self.model.eval()
        trace: Trace | None = [] if self.views.phase == BUILT else None
        loss, logits, hidden = self._run_model(trace)
        self.logits = logits
        self.hidden = hidden
        self.views.history.append(scalar(loss))
        if self._test is not None:
            test = self._decode(self.model, self._test.batch)
            self._test.measure(self.examples, logits, test=test)
        if trace is not None:
            self._stages = describe(trace, self.examples.last[0])
