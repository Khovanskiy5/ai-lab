"""Сравнение способов борьбы с переобучением на общем наборе текстов."""

from typing import TYPE_CHECKING, Final, Unpack, overload

import torch

from llm_trace.numerics._values import integer
from llm_trace.training import _dataset, _options, _training
from llm_trace.training._transformer import TinyTransformer, local_rng, validate_options

if TYPE_CHECKING:
    from llm_trace.numerics._values import Message, Payload

Variant = _options.Variant
Dataset = _dataset.Dataset
encode = _dataset.encode
split_texts = _dataset.split_texts
measure = _training.measure
STEPS, BATCH = _options.STEPS, _training.BATCH

SEED: Final = "seed"
PATIENCE: Final = "patience"
DROPOUT: Final = "dropout"
DECAY: Final = "decay"
COUNT: Final = "count"
MAX_SEED = 9999
DEFAULT_PATIENCE, MAX_PATIENCE = 4, 15
DEFAULT_DROPOUT, MAX_DROPOUT = 20, 60
DEFAULT_DECAY = 30
MAX_COUNT = 100


type _Argument = Dataset | float | None


@overload
def train_variant(dataset: Dataset, /, seed: int, **options: Unpack[Variant]) -> Payload: ...


@overload
def train_variant(*, seed: int, **options: _Argument) -> Payload: ...


def train_variant(
    dataset: Dataset | None = None, /, seed: int | None = None, **options: _Argument
) -> Payload:
    """Обучает модель с выбранной регуляризацией.

    Returns:
        История, номер выбранного шага и ошибка на тестовых данных.

    Raises:
        TypeError: Не переданы выборки и зерно или неверны параметры обучения.
    """
    # Сохраняем именованный вызов train_variant(data=..., seed=...).
    if dataset is None:
        source = options.pop("data", None)
        if not isinstance(source, tuple):
            msg = "Нужны обучающая, проверочная и тестовая выборки."
            raise TypeError(msg)
        dataset = source
    validate_options(options, Variant.__optional_keys__)
    if seed is None or not _training.is_variant(options):
        msg = "Проверьте зерно и параметры обучения."
        raise TypeError(msg)
    return _run(dataset, seed, options=options)


def _run(dataset: Dataset, seed: int, *, options: Variant) -> Payload:
    model = TinyTransformer(
        dataset[0][0],
        width=options.get("width", _options.DEFAULT_WIDTH),
        dropout=options.get(DROPOUT, 0),
        decay=options.get(DECAY, 0),
        seed=seed,
    )
    run = _training.TrainingRun.prepare(model, dataset, count=options.get(COUNT, 1))
    return run.fit(dataset[2], options.get(PATIENCE))


def _variants(settings: dict[str, int]) -> dict[str, Variant]:
    return {
        "base": {},
        "early": {PATIENCE: settings[PATIENCE]},
        DROPOUT: {DROPOUT: settings[DROPOUT] / 100},
        DECAY: {DECAY: settings[DECAY] / 100},
        "data": {COUNT: settings[COUNT]},
        "small": {"width": 8},
        "large": {"width": 32},
    }


def _settings(message: Message) -> dict[str, int]:
    return {
        SEED: integer(message.get(SEED, _options.DEFAULT_SEED), MAX_SEED),
        PATIENCE: integer(message.get(PATIENCE, DEFAULT_PATIENCE), MAX_PATIENCE, minimum=1),
        DROPOUT: integer(message.get(DROPOUT, DEFAULT_DROPOUT), MAX_DROPOUT, minimum=1),
        DECAY: integer(message.get(DECAY, DEFAULT_DECAY), 100, minimum=1),
        COUNT: integer(message.get(COUNT, MAX_COUNT), MAX_COUNT, minimum=2),
    }


def compare_training(message: Message) -> Payload:
    """Повторяет варианты обучения с общим зерном.

    Returns:
        Метрики всех вариантов, настройки и выборки.
    """
    settings = _settings(message)
    dataset = split_texts()
    runs: dict[str, Payload] = {}
    with local_rng():
        for name, options in _variants(settings).items():
            torch.default_generator.manual_seed(settings[SEED])
            runs[name] = train_variant(dataset, settings[SEED], **options)
    return {
        "runs": runs,
        "settings": settings,
        "training": dataset[0][: settings[COUNT]],
        "validation": dataset[1],
        "test": dataset[2],
    }
