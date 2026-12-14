"""Линза на выходах блоков и причинная проверка пропуском блока."""

from typing import TYPE_CHECKING

from llm_trace import trace_model
from llm_trace.labs.facts._scores import Pair, candidates, neutral
from llm_trace.numerics._values import integer, numbers, replace_state

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.numerics._values import Inputs, Message, Output, Payload


def _skip(_module: object, inputs: Inputs, output: Output) -> Output:
    return replace_state(output, inputs[0])


def _trial(pair: Pair, ids: Tensor, *, layer: int, base: Tensor) -> Payload:
    block = pair.tracer.blocks[layer - 1]
    with block.register_forward_hook(_skip):
        changed = trace_model.logits(pair.tracer, ids)[0]
    restored = trace_model.logits(pair.tracer, ids)[0]
    return pair.trial(base, changed, restored=restored)


def _changes(leaders: Tensor) -> list[int]:
    different = leaders[1:] != leaders[:-1]
    return numbers(different.nonzero().flatten() + 1)


def _report(pair: Pair, ids: Tensor, *, steps: Tensor, selected: int) -> Payload:
    changes = _changes(steps.argmax(-1))
    fallback = changes[-1] if changes else len(pair.tracer.blocks)
    layer = selected or fallback
    return {
        **pair.labels(),
        "steps": [pair.describe(row) for row in steps],
        "changes": changes,
        "pairChanges": _changes(pair.gap(steps).sign()),
        "layer": layer,
        **_trial(pair, ids, layer=layer, base=steps[-1]),
    }


def diagnose(tracer: trace_model.Tracer, message: Message) -> Payload:
    ids = tracer.encode(message.get("prompt"))
    selected = integer(message.get("layer", 0), len(tracer.blocks))
    pair = None if neutral(message) else candidates(tracer, message)
    _, scores, _ = tracer.read_states(ids)
    if pair is None:
        top = numbers(scores[-1].topk(2).indices)
        pair = Pair(tracer, top[0], top[1])
    return {
        "operation": "errors",
        "prompt": message["prompt"],
        "reference": not neutral(message),
        **_report(pair, ids, steps=scores[::2], selected=selected),
    }
