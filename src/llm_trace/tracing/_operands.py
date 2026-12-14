"""Ссылки на неизменяемые параметры Qwen и выходы двух ветвей MLP."""

from functools import partial
from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:
    from contextlib import ExitStack

    from llm_trace.qwen._blocks import Block
    from llm_trace.tracing._capture import Capture, Frame


def _linear(frame: Frame, name: str, *, layer: torch.nn.Linear) -> None:
    for field, tensor in layer.named_parameters(recurse=False):
        frame[f"_{name}_{field}"] = tensor.detach()


def _norm(frame: Frame, name: str, *, layer: torch.nn.Module) -> None:
    epsilon: object = getattr(layer, "variance_epsilon", None)
    if isinstance(epsilon, float):
        frame[f"_{name}_gain"] = layer.get_parameter("weight").detach()
        frame[f"_{name}_epsilon"] = torch.tensor(epsilon, dtype=torch.float64)


def attach(stack: ExitStack, capture: Capture, *, block: Block) -> None:
    frame = capture.frame
    attention = block.self_attn
    _norm(frame, "norm", layer=block.input_layernorm)
    _norm(frame, "post_norm", layer=block.post_attention_layernorm)
    _linear(frame, "raw_q", layer=attention.q_proj)
    _linear(frame, "raw_k", layer=attention.k_proj)
    _linear(frame, "v", layer=attention.v_proj)
    _linear(frame, "attention_out", layer=attention.o_proj)
    _branches(stack, capture, block=block)


def _branches(stack: ExitStack, capture: Capture, *, block: Block) -> None:
    mlp = block.mlp
    _linear(capture.frame, "mlp_out", layer=mlp.down_proj)
    if not isinstance(mlp, torch.nn.Module):
        return
    for name in ("gate", "up"):
        projection = mlp.get_submodule(f"{name}_proj")
        if isinstance(projection, torch.nn.Linear):
            _linear(capture.frame, name, layer=projection)
            hook = partial(capture.save_last, f"_{name}")
            stack.callback(projection.register_forward_hook(hook).remove)
