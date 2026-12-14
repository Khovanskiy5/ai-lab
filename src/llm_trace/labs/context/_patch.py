"""Карта переносов активаций между контекстами и разбор одной позиции."""

from dataclasses import dataclass, field
from itertools import batched
from time import monotonic
from typing import TYPE_CHECKING

import torch

from llm_trace.labs.context._transfer import ATTENTION_ROW, BLOCK_ROW, FIRST_HEAD, MLP_ROW, batch
from llm_trace.numerics._values import integer, numbers

if TYPE_CHECKING:
    from llm_trace.labs.context._study import Contexts, Prediction
    from llm_trace.numerics._values import Message, Payload

MAP_ROWS = 8
MAP_SECONDS = 10


def _detail(pair: Contexts, message: Message) -> Payload:
    layer = pair.study.layer(message)
    width = pair.right.size(1)
    position = integer(message.get("position"), width, minimum=1)
    predictions = batch(pair, (layer,), position=position - 1)
    return {
        "layer": layer,
        "position": position,
        "source": predictions[0],
        "base": predictions[1],
        "block": predictions[BLOCK_ROW],
        "mlp": predictions[MLP_ROW],
        "attention": predictions[ATTENTION_ROW],
        "heads": predictions[FIRST_HEAD:],
    }


def _layers(total: int, start: int) -> list[int]:
    if start:
        return list(range(start, min(start + MAP_ROWS, total + 1)))
    spaced = torch.linspace(1, total, min(total, MAP_ROWS))
    return numbers(spaced.round().int())


@dataclass(frozen=True)
class _Map:
    width: int
    baseline: dict[str, Prediction] = field(default_factory=dict)
    rows: list[Payload] = field(default_factory=list)

    def check(self, source: Prediction, base: Prediction) -> None:
        if not self.baseline:
            self.baseline.update(source=source, base=base)
        elif source["leader_id"] != self.baseline["source"]["leader_id"]:
            msg = "Лидер A неустойчив к округлению. Измените фразу."
            raise ValueError(msg)

    def append(self, layers: tuple[int, ...], predictions: list[Prediction]) -> None:
        self.check(predictions[0], predictions[1])
        cells = batched(predictions[BLOCK_ROW:], self.width, strict=True)
        for layer, row in zip(layers, cells, strict=True):
            self.rows.append({"layer": layer, "cells": list(row)})


def _map(pair: Contexts, start: int) -> Payload:
    layers = _layers(len(pair.study.tracer.blocks), start)
    grid = _Map(pair.right.size(1))
    deadline = monotonic() + MAP_SECONDS
    for chunk in batched(layers, 2, strict=False):
        if monotonic() > deadline:
            msg = "Расчёт карты занял больше 10 секунд. Сократите тексты."
            raise ValueError(msg)
        grid.append(chunk, batch(pair, chunk))
    return {**grid.baseline, "rows": grid.rows, "start": start}


def patch(pair: Contexts, message: Message, *, detail: bool) -> Payload:
    left, right = pair.left, pair.right
    if left.size(1) != right.size(1):
        msg = (
            f"Нужно одинаковое число токенов: в A их {left.size(1)}, в B — {right.size(1)}. "
            "Позиции сопоставляются по порядку, без обрезки."
        )
        raise ValueError(msg)
    total = len(pair.study.tracer.blocks)
    if detail:
        measurements = _detail(pair, message)
    else:
        measurements = _map(pair, integer(message.get("start", 0), total))
    return {**pair.describe(message), "total": total, **measurements}
