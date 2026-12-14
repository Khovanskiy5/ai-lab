"""Общие данные для обработчиков слоя и генерации."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from llm_trace.tensors import array, length, numbers

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.inspection import Recording
    from llm_trace.trace_model import Tracer
    from trace_server.debugger.control import Controller
    from trace_server.protocol import Command


@dataclass(slots=True)
class Readout:
    """Промежуточные распределения и параметры текущего вмешательства."""

    control: Controller
    tracer: Tracer = field(init=False)
    recording: Recording = field(init=False)
    disabled_layer: int = field(default=0, init=False)
    disabled_head: int = field(default=0, init=False)
    edited: bool = field(default=False, init=False)
    rows: list[Tensor] = field(default_factory=list, init=False)
    patch: tuple[int, int] | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        """Использует модель и запись текущего сеанса."""
        self.tracer = self.control.tracer
        self.recording = self.control.recording

    def begin(self, ids: Tensor, *, offset: int) -> None:
        """Открывает запись прохода и публикует начальное распределение."""
        self.edited = False
        self.rows.clear()
        self.recording.offset = offset
        tokens = numbers(ids[0])
        last = ids.narrow(1, -1, 1)
        embedding = self.tracer.model.model.embed_tokens(last)[0, 0]
        self.control.channel.send(
            "input",
            offset=offset,
            token_ids=tokens,
            tokens=[self.tracer.token(index) for index in tokens],
            reading=self.read_state(embedding),
        )

    def needs_control(self, offset: int) -> bool:
        """Проверяет вмешательство именно в текущем проходе.

        Returns:
            Нужен ли независимый пересчёт без хуков.
        """
        if self.disabled_layer or self.edited:
            return True
        return self.patch is not None and offset == self.patch[0]

    def read_state(self, state: Tensor) -> Command:
        """Читает логиты промежуточного состояния через выходную нормализацию.

        Returns:
            Пять лидеров и длина состояния.
        """
        model = self.tracer.model
        row = model.lm_head(model.model.norm(state)).softmax(-1)
        self.rows.append(row)
        return {"top": self._leaders(row), "norm": length(state).item()}

    def _leaders(self, row: Tensor) -> list[list[object]]:
        scores, indices = row.topk(5)
        pairs = zip(numbers(indices), array(scores), strict=True)
        return [[self.tracer.token(index), score] for index, score in pairs]
