"""Срезы последней позиции. Числа передаются только по запросу инспектора."""

from functools import partial
from typing import TYPE_CHECKING

import torch

from llm_trace.numerics._values import array
from llm_trace.tracing import _capture, _operands

if TYPE_CHECKING:
    from contextlib import ExitStack

    from llm_trace.numerics._values import Payload
    from llm_trace.qwen._blocks import Block

END = "end"

type Frame = _capture.Frame


class Recording:
    """Хранит срезы по номеру шага и слоя."""

    def __init__(self) -> None:
        """Начинает запись с нулевого смещения."""
        self.frames: dict[tuple[int, int], Frame] = {}
        self.donor: dict[tuple[int, int], torch.Tensor] = {}
        self.offset: int = 0

    def pin(self) -> None:
        """Сохраняет последние состояния для переноса."""
        self.donor = {}
        for key, frame in self.frames.items():
            state = frame.get(END)
            if state is not None:
                self.donor[key] = state

    def at(self, layer: int) -> Frame:
        """Находит или создаёт кадр слоя.

        Returns:
            Изменяемые срезы текущего шага.
        """
        return self.frames.setdefault((self.offset, layer), {})

    def attach(self, stack: ExitStack, index: int, *, block: Block) -> None:
        """Устанавливает перехватчики до выхода из контекста."""
        capture = _capture.Capture(self.at(index), block.self_attn.head_dim)
        capture.attach_attention(stack, block.self_attn)
        _operands.attach(stack, capture, block=block)
        for module, name in (
            (block.input_layernorm, "norm"),
            (block.post_attention_layernorm, "post_norm"),
            (block.mlp, "mlp_out"),
        ):
            hook = partial(capture.save_last, name)
            stack.callback(module.register_forward_hook(hook).remove)

    @torch.inference_mode()
    def inspect(self, offset: int, layer: int, *, head: int) -> Payload | None:
        """Выгружает срезы на выбранном шаге.

        Returns:
            Числа для инспектора или пустой результат, если кадра нет.
        """
        frame = self.frames.get((offset, layer))
        if not frame:
            return None
        snapshot: Payload = {}
        for key, tensor in frame.items():
            if tensor.ndim == 1 and not key.startswith("_"):
                snapshot[key] = array(tensor)
        if _capture.QUERY in frame:
            snapshot.update(_capture.read_head(frame, head))
        # У будущего слоя могут быть ссылки на параметры, но ещё нет ни одного результата.
        return snapshot or None
