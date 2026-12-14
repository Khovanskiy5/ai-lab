"""Перехват проекций и выделение одной головы внимания."""

from dataclasses import dataclass, field
from functools import partial
from math import sqrt
from typing import TYPE_CHECKING

from transformers.models.qwen2 import modeling_qwen2

from llm_trace.numerics._values import array
from llm_trace.tracing import _equations

if TYPE_CHECKING:
    from contextlib import ExitStack

    import torch

    from llm_trace.numerics._values import Inputs, Payload
    from llm_trace.qwen._blocks import Attention
    from llm_trace.qwen._io import Rotary

QUERY, KEY, VECTOR = "q", "k", "v"

type Frame = _equations.Frame
NORM = "norm"
QUERY_WEIGHT = "_raw_q_weight"


@dataclass(slots=True)
class Capture:
    frame: Frame
    head_dim: int
    projections: Frame = field(default_factory=dict)
    rotary: Rotary = modeling_qwen2

    def attach_attention(self, stack: ExitStack, attn: Attention) -> None:
        projections = {QUERY: attn.q_proj, KEY: attn.k_proj, VECTOR: attn.v_proj}
        for name, proj in projections.items():
            registration = proj.register_forward_hook(partial(self.project, name))
            stack.callback(registration.remove)
        # Для восстановления RoPE нужны именованные аргументы внимания.
        with_kwargs = True
        registration = attn.register_forward_hook(self.save_attention, with_kwargs=with_kwargs)
        stack.callback(registration.remove)
        stack.callback(attn.o_proj.register_forward_pre_hook(self.save_heads).remove)

    def project(self, name: str, _module: object, _inputs: Inputs, output: torch.Tensor) -> None:
        heads = output.view(1, output.size(1), -1, self.head_dim)
        self.projections[name] = heads.transpose(1, 2)
        if name == QUERY:
            self.frame["raw_q"] = heads[0, -1].clone()
        if name == KEY:
            self.frame["raw_k"] = self.projections[name][0].clone()

    def save_last(self, name: str, _module: object, _inputs: Inputs, output: torch.Tensor) -> None:
        self.frame[name] = output[0, -1].clone()
        if name == NORM:
            self.frame["sources"] = output[0].clone()

    def save_attention(
        self,
        _module: object,
        _inputs: Inputs,
        kwargs: dict[str, tuple[torch.Tensor, torch.Tensor]],
        output: tuple[torch.Tensor, torch.Tensor],
    ) -> None:
        projections = self.projections
        # Повторяем только поворот RoPE с теми же cos/sin, что и у модели.
        cos, sin = kwargs["position_embeddings"]
        query, keys = self.rotary.apply_rotary_pos_emb(
            projections[QUERY], projections[KEY], cos=cos, sin=sin
        )
        self.frame.update(
            cos=cos[0],
            sin=sin[0],
            q=query[0].select(1, -1).clone(),
            k=keys[0].clone(),
            v=projections[VECTOR][0].clone(),
            attention=output[1][0].select(1, -1).clone(),
            attention_out=output[0][0, -1].clone(),
        )
        projections.clear()

    def save_heads(self, _module: object, inputs: Inputs) -> None:
        last = inputs[0][0, -1]
        mixed = last.view(-1, self.head_dim)
        self.frame["mixed"] = mixed.clone()


def read_head(frame: Frame, head: int) -> Payload:
    # В Qwen2.5 несколько голов запросов используют одни ключи и значения.
    heads_per_group = len(frame[QUERY]) // len(frame[KEY])
    group = head // heads_per_group
    query = frame[QUERY][head]
    keys = frame[KEY][group]
    snapshot: Payload = {
        "head": head + 1,
        QUERY: array(query),
        KEY: array(keys),
        VECTOR: array(frame[VECTOR][group]),
        "weights": array(frame["attention"][head]),
        "group": group + 1,
        "logits": array(keys @ query / sqrt(query.numel())),
        "mixed": array(frame["mixed"][head]),
    }
    if QUERY_WEIGHT in frame:
        snapshot["equations"] = _equations.equations(frame, head, group=group)
    return snapshot
