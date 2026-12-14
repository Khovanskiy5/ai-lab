"""Отдельные эксперименты: один вес, проекция, причинная маска, отключение компонентов."""

import json
from pathlib import Path

import torch

from llm_trace import trace_model
from llm_trace.labs.parameters import _ablation, _weight
from llm_trace.numerics import _values
from llm_trace.numerics._projection import embedding_points
from llm_trace.qwen import _inventory
from llm_trace.training import _transformer

TinyTransformer = _transformer.TinyTransformer
overfit_trial = _transformer.overfit_trial
inventory = _inventory.inventory
integer = _values.integer
logits = trace_model.logits
ablate = _ablation.ablate
weight_trial = _weight.weight_trial

WEIGHT, SCAN, SPACE, MATRIX = "weight", "scan", "space", "matrix"
MAX_FACTOR, MIN_UNIQUE = _weight.MAX_FACTOR, 2


def _unique_tokens(ids: torch.Tensor) -> list[int]:
    unique = list(dict.fromkeys(_values.numbers(ids[0])))
    if len(unique) < MIN_UNIQUE:
        msg = "Для проекции нужны хотя бы два разных токена."
        raise ValueError(msg)
    return unique


def project(tracer: trace_model.Tracer, ids: torch.Tensor) -> _values.Payload:
    """Проецирует уникальные эмбеддинги.

    Returns:
        Координаты, доля дисперсии и попарные сходства.
    """
    unique = _unique_tokens(ids)
    decoder = tracer.model.model
    vectors = decoder.embed_tokens.weight[unique].double()
    similarity = torch.nn.functional.normalize(vectors)
    projection = embedding_points(vectors)
    return {
        "tokens": [tracer.token(index) for index in unique],
        "points": _values.array(projection[0]),
        "fraction": projection[1],
        "similarities": _values.array(similarity @ similarity.T),
    }


def _matrix(
    tracer: trace_model.Tracer, ids: torch.Tensor, *, layer: int, message: _values.Message
) -> _values.Payload:
    head = integer(message.get("head"), tracer.model.config.num_attention_heads, minimum=1)
    prediction = tracer.model(ids, use_cache=False, output_attentions=True, logits_to_keep=1)
    if prediction.attentions is None:
        error = "Модель не вернула веса внимания."
        raise RuntimeError(error)
    attention = prediction.attentions[layer - 1]
    return {
        "tokens": [tracer.token(index) for index in _values.numbers(ids[0])],
        "matrix": _values.array(attention[0, head - 1]),
    }


def _visualize(
    tracer: trace_model.Tracer, ids: torch.Tensor, *, layer: int, message: _values.Message
) -> _values.Payload:
    kind = message.get("kind")
    if kind == SPACE:
        return project(tracer, ids)
    if kind == MATRIX:
        return _matrix(tracer, ids, layer=layer, message=message)
    msg = "Неизвестный вид эксперимента."
    raise ValueError(msg)


@torch.inference_mode()
def experiment(tracer: trace_model.Tracer, message: _values.Message) -> _values.Payload:
    """Выбирает эксперимент для заданного слоя.

    Returns:
        Измерения на токенах входной фразы.
    """
    ids = tracer.encode(message.get("prompt"))
    layer = integer(message.get("layer"), len(tracer.blocks), minimum=1)
    block = tracer.blocks[layer - 1]
    kind = message.get("kind")
    if kind == WEIGHT:
        return weight_trial(tracer, ids, block=block, message=message)
    if kind == SCAN:
        return ablate(tracer, ids, block=block)
    return _visualize(tracer, ids, layer=layer, message=message)


if __name__ == "__main__":
    SOURCE_DIRECTORY = "src"
    torch.set_num_threads(4)
    example = overfit_trial("кот спит. пёс бежит.", "кот бежит. пёс спит.", position=5)
    root = Path(__file__).resolve().parents[2]
    if root.name == SOURCE_DIRECTORY:
        root = root.parent
    destination = root / "web/app/data/overfit.json"
    destination.parent.mkdir(exist_ok=True)
    payload = json.dumps(example, ensure_ascii=False, indent=2)
    destination.write_text(f"{payload}\n", encoding="utf-8")
