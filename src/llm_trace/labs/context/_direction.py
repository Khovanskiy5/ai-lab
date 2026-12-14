"""Оценка направления на обучающих парах и проверка сдвига."""

from dataclasses import dataclass
from math import isfinite
from typing import TYPE_CHECKING

from llm_trace.labs.context._pairs import PHRASE_TOKENS, Pairs
from llm_trace.numerics._tensor_ops import length
from llm_trace.numerics._values import hidden_state, is_number, replace_state

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.labs.context._study import Study
    from llm_trace.numerics._values import Inputs, Message, Output, Payload
    from llm_trace.qwen._blocks import Block

MAX_STRENGTH = 2
MIN_LENGTH = 1e-10


@dataclass(frozen=True)
class _Shift:
    delta: Tensor

    def __call__(self, _module: object, _inputs: Inputs, output: Output) -> Output:
        hidden = hidden_state(output).clone()
        hidden[1, -1] += self.delta.to(hidden)
        return replace_state(output, hidden)

    def compare(self, study: Study, block: Block, *, prompt: Tensor) -> Payload:
        batch = prompt.expand(2, -1)
        with block.register_forward_hook(self):
            scores = study.logits(study.tracer, batch)
            before, after = scores.softmax(-1)
        target = int(before.argmax().item())
        return {"before": study.predict(before, target), "after": study.predict(after, target)}


def _strength(strength: object) -> int | float:
    if not is_number(strength) or not -MAX_STRENGTH <= strength <= MAX_STRENGTH:
        msg = "Сила сдвига должна быть числом от −2 до 2."
        raise ValueError(msg)
    return strength


@dataclass(frozen=True)
class _Direction:
    vector: Tensor
    magnitude: float
    rows: list[Payload]

    @classmethod
    def estimate(cls, study: Study, block: Block, *, pairs: Pairs) -> _Direction:
        differences = pairs.differences(study, block)
        vector = differences[: pairs.count].mean(0)
        magnitude = length(vector).item()
        if not isfinite(magnitude) or magnitude < MIN_LENGTH:
            msg = "Средняя разность нулевая. Подберите другие пары."
            raise ValueError(msg)
        rows = pairs.rows(study, differences, unit=vector / magnitude)
        return cls(vector, magnitude, rows)


def _evaluate(study: Study, message: Message, *, block: Block, strength: float) -> Payload:
    pairs = Pairs.read(study, message)
    prompt = study.encode(message.get("prompt"), PHRASE_TOKENS)
    estimate = _Direction.estimate(study, block, pairs=pairs)
    shift = _Shift(estimate.vector * strength)
    return {
        "length": estimate.magnitude,
        "train": estimate.rows[: pairs.count],
        "test": estimate.rows[pairs.count :],
        "prompt": message["prompt"],
        **shift.compare(study, block, prompt=prompt),
    }


def direction(study: Study, message: Message) -> Payload:
    layer = study.layer(message)
    strength = _strength(message.get("strength"))
    block = study.tracer.blocks[layer - 1]
    return {
        "layer": layer,
        "strength": strength,
        **_evaluate(study, message, block=block, strength=strength),
    }
