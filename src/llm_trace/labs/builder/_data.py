"""Параметры учебного декодера и подготовка мини-пакета."""

from dataclasses import InitVar, asdict, dataclass, field
from itertools import repeat
from types import MappingProxyType
from typing import TYPE_CHECKING

import torch

from llm_trace.labs.builder import _architecture
from llm_trace.labs.builder._validation import bounded_int, bounded_number, choice, is_message
from llm_trace.numerics._values import is_list

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message

MAX_STEPS = 300
RULE_STEPS = 1500
MAX_ROWS, MAX_LINE, MAX_WORD, MAX_WORDS = 16, 160, 32, 96
MIN_WORDS = 2
MAX_MLP, MAX_CONTEXT, MAX_SEED = 192, 32, 99999
TEXT = "text"
TASKS = (TEXT, "add", "subtract", "multiply")
MIN_RATE, MAX_RATE = 0.0001, 0.1
MAX_DROPOUT = 0.5
OPTIMIZERS = MappingProxyType(
    {
        "SGD": torch.optim.SGD,
        "Adam": torch.optim.Adam,
        "AdamW": torch.optim.AdamW,
    }
)
ACTIVATIONS = MappingProxyType(
    {
        "GELU": torch.nn.GELU,
        "ReLU": torch.nn.ReLU,
        "SiLU": torch.nn.SiLU,
        "Tanh": torch.nn.Tanh,
    }
)


@dataclass(frozen=True)
class Config:
    width: int = 16
    heads: int = 2
    layers: int = 2
    mlp: int = 32
    context: int = 8
    dropout: float = field(default_factory=float)
    rate: float = 0.01
    optimizer: str = "AdamW"
    activation: str = "GELU"
    attention: bool = True
    residual: bool = True
    seed: int = 42
    blocks: list[_architecture.Block] | None = None
    task: str = TEXT

    def __post_init__(self) -> None:
        if self.task != TEXT and self.context < MIN_WORDS:
            error = "Для правила нужны оба числа: увеличьте контекст до двух позиций."
            raise ValueError(error)
        if self.blocks is not None:
            _architecture.validate(self.blocks, self.width, heads=self.heads)
        elif self.attention and self.width % self.heads:
            msg = "Ширина должна делиться на число голов без остатка."
            raise ValueError(msg)

    @property
    def limit(self) -> int:
        return MAX_STEPS if self.task == TEXT else RULE_STEPS

    def plan(self) -> list[_architecture.Block]:
        # В обычном режиме сохраняем порядок и имена тензоров исходного декодера.
        if self.blocks is not None:
            return self.blocks
        kind = "pair" if self.attention else _architecture.MLP
        nodes: list[_architecture.Block] = []
        for index in range(self.layers):
            source = index if self.residual else None
            nodes.append(_architecture.Block(kind, self.width, source))
        return nodes

    def settings(self, options: object) -> Message:
        merged: dict[str, object] = asdict(self)
        if not is_message(options) or set(options) - merged.keys():
            msg = "Неизвестные параметры модели."
            raise ValueError(msg)
        merged.update(options)
        return merged


def switch(flag: object) -> bool:
    if isinstance(flag, bool):
        return flag
    msg = "Внимание и остаточные связи можно включить или выключить."
    raise ValueError(msg)


def configuration(settings: object) -> Config:
    options = Config().settings(settings)
    return Config(
        width=bounded_int(options["width"], "Ширина", low=8, high=_architecture.MAX_WIDTH),
        heads=bounded_int(options["heads"], "Головы", low=1, high=8),
        layers=bounded_int(options["layers"], "Блоки", low=1, high=4),
        mlp=bounded_int(options["mlp"], "Ширина MLP", low=4, high=MAX_MLP),
        context=bounded_int(options["context"], "Контекст", low=1, high=MAX_CONTEXT),
        seed=bounded_int(options["seed"], "Зерно", low=0, high=MAX_SEED),
        rate=bounded_number(options["rate"], "Скорость", low=MIN_RATE, high=MAX_RATE),
        dropout=bounded_number(options["dropout"], "Dropout", low=0, high=MAX_DROPOUT),
        attention=switch(options["attention"]),
        residual=switch(options["residual"]),
        activation=choice(
            options["activation"], ACTIVATIONS, error="Неизвестная функция активации."
        ),
        blocks=_architecture.architecture(options["blocks"]),
        task=choice(options["task"], TASKS, error="Неизвестная задача."),
        optimizer=choice(options["optimizer"], OPTIMIZERS, error="Выберите SGD, Adam или AdamW."),
    )


def _line(line: object) -> tuple[str, list[str]]:
    if not isinstance(line, str) or not 1 <= len(line) <= MAX_LINE:
        msg = "В каждой фразе должно быть от 1 до 160 символов."
        raise ValueError(msg)
    words = line.split()
    longest = max(map(len, words), default=0)
    if len(words) < MIN_WORDS or longest > MAX_WORD:
        msg = "Нужно минимум два слова в строке, до 32 символов каждое."
        raise ValueError(msg)
    return line, words


@dataclass(eq=False)
class Examples:
    examples: InitVar[object]
    context: InitVar[int]
    vocabulary: list[str] | None = None
    lines: list[str] = field(init=False)
    words: list[str] = field(init=False)
    inputs: list[list[str]] = field(init=False)
    targets: list[str] = field(init=False)
    first: int = field(init=False)
    tokens: torch.Tensor = field(init=False)
    last: torch.Tensor = field(init=False)
    labels: torch.Tensor = field(init=False)

    def __post_init__(self, examples: object, context: int) -> None:
        limit = MAX_ROWS if self.vocabulary is None else len(self.vocabulary) ** 2
        if not is_list(examples) or not 1 <= len(examples) <= limit:
            msg = "Нужно от 1 до 16 фраз."
            raise ValueError(msg)
        parsed = [_line(line) for line in examples]
        self.lines = [line for line, _ in parsed]
        self._prepare([words for _, words in parsed], context)
        self._encode()

    def _prepare(self, rows: list[list[str]], context: int) -> None:
        self.words = self.vocabulary or sorted({word for row in rows for word in row})
        if not MIN_WORDS <= len(self.words) <= MAX_WORDS:
            msg = "В словаре должно быть от 2 до 96 разных слов."
            raise ValueError(msg)
        start = -context - 1
        self.inputs = [row[start:-1] for row in rows]
        self.targets = [row[-1] for row in rows]

    def _encode(self) -> None:
        ids = {word: index for index, word in enumerate(self.words)}
        self.first = ids[self.targets[0]]
        self.tokens = self._padded_tokens(ids)
        last = [len(row) - 1 for row in self.inputs]
        self.last = torch.tensor(last)
        self.labels = torch.tensor([ids[word] for word in self.targets])

    def _padded_tokens(self, ids: dict[str, int]) -> torch.Tensor:
        width = max(map(len, self.inputs))
        tokens: list[list[int]] = []
        for row in self.inputs:
            # Дополнение справа не видно с полезных позиций благодаря причинной маске.
            encoded = [ids[word] for word in row]
            encoded.extend(repeat(0, width - len(row)))
            tokens.append(encoded)
        return torch.tensor(tokens)
