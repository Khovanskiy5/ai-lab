"""Краткоживущие хуки одного блока трансформера."""

from typing import TYPE_CHECKING

from llm_trace.tensors import array, length, numbers
from trace_server.actions import END

if TYPE_CHECKING:
    from contextlib import ExitStack

    from torch import Tensor

    from llm_trace.inspection import Frame
    from llm_trace.tensors import Block
    from trace_server.debugger.readout import Readout


def _patch(run: Readout, output: Tensor, *, layer: int) -> tuple[Tensor, bool]:
    location = (run.recording.offset, layer)
    if run.patch != location:
        return output, False
    patched = output.clone()
    patched[0, -1] = run.recording.donor[location]
    return patched, True


class LayerHooks:
    """Замыкает данные слоя на время одного прохода."""

    def __init__(self, run: Readout, *, index: int) -> None:
        """Закрепляет слой и параметры обхода на один проход."""
        self._run: Readout = run
        self._index: int = index
        self._frame: Frame = run.recording.at(index)
        disabled = index == run.disabled_layer
        self._head: int = run.disabled_head if disabled else 0
        self._bypass: bool = disabled and not self._head
        self._changes: dict[str, object] | None = None
        self._neurons: list[list[float]] = []

    def attach(self, stack: ExitStack, *, block: Block) -> None:
        """Подписывает только те операции, которые реально наблюдаются."""
        stack.callback(block.register_forward_pre_hook(self._before).remove)
        if self._head:
            stack.callback(block.self_attn.o_proj.register_forward_pre_hook(self._mask).remove)
        if not self._bypass:
            self._run.recording.attach(stack, self._index, block=block)
            norm = block.post_attention_layernorm
            stack.callback(norm.register_forward_pre_hook(self._middle).remove)
            stack.callback(block.mlp.down_proj.register_forward_pre_hook(self._activation).remove)
        stack.callback(block.register_forward_hook(self._end).remove)

    def _before(self, _module: object, inputs: tuple[Tensor, ...]) -> None:
        state = inputs[0][0, -1]
        self._frame["before"] = state.clone()

    def _mask(self, _module: object, inputs: tuple[Tensor, ...]) -> tuple[Tensor]:
        output = inputs[0].clone()
        width = output.size(-1) // self._run.control.heads
        end = self._head * width
        output[..., end - width : end] = 0
        return (output,)

    def _middle(self, _module: object, inputs: tuple[Tensor, ...]) -> None:
        state = inputs[0][0, -1]
        self._frame["middle"] = state.clone()
        self._run.control.channel.send(
            "middle",
            layer=self._index,
            reading=self._run.read_state(state),
            attention=array(self._frame["attention"]),
            delta=length(state - self._frame["before"]).item(),
        )
        self._run.control.checkpoint(self._index, phase="middle")

    def _activation(self, _module: object, inputs: tuple[Tensor, ...]) -> tuple[Tensor]:
        hidden = inputs[0]
        if self._run.control.edit is not None:
            self._run.edited = True
            neuron, activation = self._run.control.edit
            self._run.control.edit = None
            self._changes = {
                "neuron": neuron,
                "before": hidden[0, -1, neuron].item(),
                "after": activation,
            }
            hidden = hidden.clone()
            hidden[0, -1, neuron] = activation
        activations = hidden[0, -1]
        self._frame["neurons"] = activations.clone()
        indices = numbers(activations.abs().topk(8).indices)
        self._neurons = [[index, float(activations[index])] for index in indices]
        return (hidden,)

    def _end(self, _module: object, inputs: tuple[Tensor, ...], output: Tensor) -> Tensor:
        if self._bypass:
            output = inputs[0]
        output, patched = _patch(self._run, output, layer=self._index)
        self._frame["end"] = output[0, -1].clone()
        watch = self._run.control.settings.watch
        sample = watch.sample(self._frame, layer=self._index, bypass=self._bypass)
        self._run.control.channel.send(
            END,
            layer=self._index,
            reading=self._run.read_state(self._frame["end"]),
            delta=0 if self._bypass else length(self._frame["mlp_out"]).item(),
            edit=self._changes,
            patched=patched,
            sample=sample,
            neurons=self._neurons,
            bypass=self._bypass,
        )
        hit = bool(sample and sample["hit"])
        self._run.control.checkpoint(self._index, phase=END, hit=hit)
        return output
