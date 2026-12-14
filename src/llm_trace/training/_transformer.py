"""Посимвольный трансформер и независимая проверка переобучения."""

from typing import TYPE_CHECKING, Unpack, final, override

import torch

from llm_trace.numerics._tensor_ops import backward, tensor_call
from llm_trace.numerics._values import integer, numbers
from llm_trace.training import _options as config
from llm_trace.training._dataset import encode
from llm_trace.training._model import CausalEncoder, SymbolForecast, next_symbol_loss

if TYPE_CHECKING:
    from llm_trace.numerics._values import Payload

GENERATED_SYMBOLS = 18
MIN_TEXT, MAX_TEXT = config.MIN_TEXT, config.MAX_TEXT
MIN_SYMBOLS, MAX_SYMBOLS = config.MIN_SYMBOLS, config.MAX_SYMBOLS
ModelOptions = config.ModelOptions
local_rng = config.local_rng
validate_options = config.validate_options


@final
class TinyTransformer(CausalEncoder):
    """Один причинный блок, две головы, словарь из символов введённого текста."""

    def __init__(self, text: object, **options: Unpack[ModelOptions]) -> None:
        validate_options(options, ModelOptions.__optional_keys__)
        text = config.training_text(text)
        width = options.get("width", config.DEFAULT_WIDTH)
        dropout = options.get("dropout", 0)
        with local_rng():
            torch.default_generator.manual_seed(options.get("seed", config.DEFAULT_SEED))
            super().__init__(text, width, dropout=dropout)
            self.out = torch.nn.Linear(width, len(self.alphabet))
        decay = options.get("decay", config.DEFAULT_DECAY)
        self.optimizer: torch.optim.Optimizer = torch.optim.AdamW(
            self.parameters(), lr=config.LEARNING_RATE, weight_decay=decay
        )
        self.steps = 0

    @override
    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        return tensor_call(self.out, self._encode_context(ids))

    def loss(self, ids: torch.Tensor | None = None) -> torch.Tensor:
        if ids is None:
            ids = self.ids
        scores = tensor_call(self, ids[..., :-1])
        return next_symbol_loss(scores, ids)

    def update_weights(self, ids: torch.Tensor | None = None) -> None:
        self.optimizer.zero_grad()
        backward(self.loss(ids))
        self.optimizer.step()
        self.steps += 1

    def train_steps(self, steps: object) -> Payload:
        count = integer(steps, config.STEPS)
        with torch.no_grad():
            history = [self.loss().item()]
        for _ in range(count):
            self.update_weights()
            with torch.no_grad():
                history.append(self.loss().item())
        with torch.no_grad():
            return {
                "text": self.text,
                "history": history,
                "steps": self.steps,
                "parameters": sum(parameter.numel() for parameter in self.parameters()),
                "generated": self._generate(),
                "weight": self.out.weight[0, 0].item(),
                "symbol": self.alphabet[0],
            }

    @torch.no_grad()
    def _generate(self) -> str:
        sequence = self.ids[..., :2]
        for _ in range(GENERATED_SYMBOLS):
            row = tensor_call(self, sequence)[0, -1]
            symbol = row.argmax().view(1, 1)
            sequence = torch.cat([sequence, symbol], dim=1)
        indices = numbers(sequence[0])
        return "".join(self.alphabet[index] for index in indices)


@torch.no_grad()
def _evaluate(model: TinyTransformer, ids: torch.Tensor, *, position: int) -> Payload:
    scores = tensor_call(model, ids[..., :-1])[0]
    forecast = SymbolForecast.from_scores(scores, ids[0], position=position)
    leader = forecast.leader
    train_loss = model.loss().item()
    validation_loss = torch.nn.functional.cross_entropy(scores, ids[0, 1:])
    return {
        "train": train_loss,
        "validation": validation_loss.item(),
        "prediction": model.alphabet[leader],
        "confidence": forecast.probabilities[leader].item(),
        "correct": forecast.correct,
    }


def _validation(model: TinyTransformer, validation: str) -> torch.Tensor:
    if set(validation) - set(model.alphabet):
        msg = "В проверочном тексте есть символы, которых нет в учебном."
        raise ValueError(msg)
    return encode([validation], model.alphabet)


def _history(model: TinyTransformer, ids: torch.Tensor, *, position: int) -> list[Payload]:
    history = [_evaluate(model, ids, position=position)]
    for _ in range(config.STEPS):
        model.update_weights()
        history.append(_evaluate(model, ids, position=position))
    return history


def overfit_trial(train: object, validation: object, *, position: object) -> Payload:
    """Снимает метрики до обучения и после каждого шага отдельной модели.

    Returns:
        Проверочная позиция и история сравнения.

    Raises:
        ValueError: Неверная длина проверочной строки.
    """
    if not isinstance(validation, str) or not MIN_SYMBOLS <= len(validation) <= MAX_TEXT:
        msg = "Для проверки нужно от 2 до 128 символов."
        raise ValueError(msg)
    position = integer(position, len(validation) - 1, minimum=1)
    model = TinyTransformer(train)
    ids = _validation(model, validation)
    history = _history(model, ids, position=position)
    return {
        "train": train,
        "validation": validation,
        "prefix": validation[:position],
        "expected": validation[position],
        "history": history,
    }
