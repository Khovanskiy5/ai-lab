"""Посимвольное кодирование и воспроизводимое разбиение перестановок фраз."""

from csv import reader
from itertools import permutations
from pathlib import Path

import torch

type Dataset = tuple[list[str], list[str], list[str]]


def _sentence(subjects: tuple[str, ...], verbs: tuple[str, ...]) -> str:
    pairs = zip(subjects, verbs, strict=True)
    return " ".join(f"{subject} {verb}." for subject, verb in pairs)


def _permutations() -> list[str]:
    # Каждая строка содержит ровно те же слова и символы, но в другом порядке.
    return [
        _sentence(subjects, verbs)
        for subjects in permutations(("кот", "пёс", "лев", "тигр"))
        for verbs in permutations(("спит", "бежит", "сидит", "стоит"))
    ]


def _distribute(texts: list[str], groups: dict[str, list[str]]) -> None:
    # Индексы фиксируют исходное разбиение (seed 123) независимо от реализации генератора.
    with Path(__file__).with_name("split.csv").open(encoding="ascii", newline="") as manifest:
        for group, index in reader(manifest):
            groups[group].append(texts[int(index)])


def split_texts() -> Dataset:
    """Фиксирует проверочную фразу и порядок остальных примеров.

    Returns:
        Обучающая, проверочная и тестовая выборки.
    """
    texts = _permutations()
    first = texts.pop(0)
    probe = "кот бежит. пёс спит. лев стоит. тигр сидит."
    texts.remove(probe)
    groups: dict[str, list[str]] = {"train": [first], "validation": [probe], "test": []}
    _distribute(texts, groups)
    return groups["train"], groups["validation"], groups["test"]


def encode(texts: list[str], alphabet: list[str]) -> torch.Tensor:
    """Кодирует символы общим словарём.

    Returns:
        Пакет последовательностей индексов.
    """
    indices = {char: index for index, char in enumerate(alphabet)}
    return torch.tensor([[indices[char] for char in text] for text in texts])
