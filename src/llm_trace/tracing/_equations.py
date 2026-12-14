"""Операнды только выбранной головы, позиции запроса и группы ключей."""

from base64 import b64encode
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from torch import Tensor

    from llm_trace.numerics._values import Payload

type Frame = dict[str, Tensor]

PREFIX = 2
ALL_ROWS = slice(None)
REST = slice(PREFIX, None)
RAW_Q, RAW_K = "raw_q", "raw_k"
MLP_OUT, NEURONS, POST_NORM = "mlp_out", "neurons", "post_norm"


def _pack(tensor: Tensor) -> str:
    # Без десятичных строк: четыре байта на число до кодирования в Base64.
    entries = tensor.detach().cpu().numpy()
    raw = entries.astype("<f4", copy=False).tobytes()
    return b64encode(raw).decode("ascii")


def _projection(frame: Frame, name: str, *, inputs: Tensor, rows: slice = ALL_ROWS) -> Payload:
    matrix = frame[f"_{name}_weight"][rows]
    bias = frame.get(f"_{name}_bias")
    # Считаем хвост независимо от проверяемого выхода, а не вычитаем из него начало.
    rest = matrix[..., REST].t()
    tail = inputs[..., REST] @ rest
    terms: Payload = {
        "width": matrix.size(1),
        "x": _pack(inputs[..., :PREFIX]),
        "w": _pack(matrix[..., :PREFIX]),
        "tail": _pack(tail),
    }
    if bias is not None:
        terms["bias"] = _pack(bias[rows])
    return terms


def _attention(frame: Frame, head: int, *, group: int) -> Payload:
    width = frame["q"].size(1)
    query = slice(head * width, (head + 1) * width)
    shared = slice(group * width, (group + 1) * width)
    sources = frame["sources"]
    return {
        RAW_Q: _projection(frame, RAW_Q, inputs=sources[-1], rows=query),
        RAW_K: _projection(frame, RAW_K, inputs=sources, rows=shared),
        "v": _projection(frame, "v", inputs=sources, rows=shared),
        "attention_out": _projection(frame, "attention_out", inputs=frame["mixed"].flatten()),
    }


def _mlp(frame: Frame, operands: Payload, *, linear: Payload) -> None:
    for name in ("gate", "up"):
        branch = frame.get(f"_{name}")
        if branch is not None:
            operands[name] = _pack(branch)
            linear[name] = _projection(frame, name, inputs=frame[POST_NORM])
    if MLP_OUT in frame and NEURONS in frame:
        linear[MLP_OUT] = _projection(frame, MLP_OUT, inputs=frame[NEURONS])


def equations(frame: Frame, head: int, *, group: int) -> Payload:
    linear = _attention(frame, head, group=group)
    operands: Payload = {
        "linear": linear,
        RAW_Q: _pack(frame[RAW_Q][head]),
        RAW_K: _pack(frame[RAW_K][group]),
        "cos": _pack(frame["cos"]),
        "sin": _pack(frame["sin"]),
    }
    for name in ("norm", POST_NORM):
        if name in frame and f"_{name}_gain" in frame:
            operands[name] = {
                "gain": _pack(frame[f"_{name}_gain"]),
                "epsilon": frame[f"_{name}_epsilon"].item(),
            }
    if POST_NORM in frame:
        _mlp(frame, operands, linear=linear)
    return operands
