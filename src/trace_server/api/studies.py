"""Маршрутизация лабораторных опытов одного подключения."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from llm_trace.builder_lab import BuilderLab
from llm_trace.comparison import compare_training
from llm_trace.experiments import TinyTransformer, experiment, overfit_trial
from llm_trace.geometry import geometry
from trace_server import protocol
from trace_server.api.catalog import STUDIES

if TYPE_CHECKING:
    from llm_trace.trace_model import Tracer

BUILDER = "builder"


@dataclass(slots=True)
class Studies:
    """Обучаемые модели изолированы между подключениями."""

    tracer: Tracer
    builder: BuilderLab = field(default_factory=BuilderLab)
    tiny: TinyTransformer | None = None

    def run(self, message: protocol.Command) -> object:
        """Запускает выбранный опыт, не маршрутизируя команды отладчика.

        Returns:
            Данные опыта для ответа вкладке.
        """
        match message.get("kind"):
            case "study":
                name = message.get("name")
                output = self._study(name, options=message.get("options"))
                response = {"name": name, "output": output}
            case "geometry":
                response = geometry(self.tracer, message)
            case "compare":
                response = compare_training(message)
            case "overfit":
                response = overfit_trial(
                    message.get("prompt"),
                    message.get("validation"),
                    position=message.get("position"),
                )
            case "train":
                response = self._train(message)
            case _:
                response = experiment(self.tracer, message)
        return response

    def _study(self, name: object, *, options: object) -> object:
        if not protocol.is_command(options) or not isinstance(name, str):
            error_message = "Ожидаются название опыта и его настройки."
            raise TypeError(error_message)
        if name == BUILDER:
            return self.builder.run(options)
        if name not in STUDIES:
            error_message = "Неизвестный учебный опыт."
            raise ValueError(error_message)
        return STUDIES[name](self.tracer, options)

    def _train(self, message: protocol.Command) -> object:
        if message.get("reset"):
            self.tiny = TinyTransformer(message.get("prompt"))
        if self.tiny is None:
            error_message = "Сначала создайте учебную модель."
            raise ValueError(error_message)
        return self.tiny.train_steps(message.get("steps"))
