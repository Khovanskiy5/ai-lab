"""Один запуск генерации: история и контрольный проход."""

from contextlib import ExitStack
from typing import TYPE_CHECKING, final

import torch

from llm_trace.experiments import integer as number
from llm_trace.tensors import array, is_list, numbers
from trace_server.actions import Action
from trace_server.debugger.hooks import LayerHooks
from trace_server.debugger.readout import Readout
from trace_server.protocol import MAX_TOKENS

if TYPE_CHECKING:
    from trace_server.debugger.control import Controller
    from trace_server.protocol import Command


def _transfer(run: Readout, message: Command, *, limit: int) -> tuple[int, int] | None:
    if not message.get("patch_layer"):
        return None
    offset = number(message.get("patch_offset"), limit - 1)
    layer = number(message["patch_layer"], run.control.count, minimum=1)
    location = (offset, layer)
    if run.disabled_layer or location not in run.recording.donor:
        error_message = "Закрепите проход с нужным слоем и отмените отключение блоков."
        raise ValueError(error_message)
    return location


def _append(ids: torch.Tensor, target: int) -> torch.Tensor:
    token = ids.new_tensor([[target]])
    return torch.cat((ids, token), dim=1)


@final
class Execution(Readout):
    """Состояние одной генерации, не переживающее новый запрос."""

    def __init__(self, control: Controller) -> None:
        """Создаёт независимую историю генерации."""
        super().__init__(control)
        self._watched: list[int] = []
        self._start_length: int = 0

    @torch.inference_mode()
    def run(self, message: Command) -> str:
        """Выполняет шаги до конца текста, лимита или команды остановки.

        Returns:
            Причина завершения генерации.
        """
        ids = self.tracer.encode(message.get("prompt"))
        self._start_length = ids.size(1)
        limit = number(message.get("limit", 1), MAX_TOKENS, minimum=1)
        self._configure(message, limit=limit)
        with ExitStack() as cleanup:
            cleanup.callback(self.rows.clear)
            for offset in range(limit):
                ids, finished = self._predict(ids, offset=offset)
                if finished:
                    return "eos"
            return "limit"

    def _comparison(self, ids: torch.Tensor, *, logits: torch.Tensor, candidate: int) -> Command:
        # Те же входные ID, без хуков. Контроль не меняет сгенерированный контекст.
        prediction = self.tracer.model(ids, use_cache=False, logits_to_keep=1)
        clean = prediction.logits[0, -1]
        leader = int(clean.argmax())
        other = leader
        if leader == candidate:
            other = int(clean.topk(2).indices[1])
        return {
            "leader": self.tracer.token(leader),
            "candidate": self.tracer.token(candidate),
            "other": self.tracer.token(other),
            "before": clean.softmax(-1)[candidate].item(),
            "after": logits.softmax(-1)[candidate].item(),
            "gap_before": (clean[candidate] - clean[other]).item(),
            "gap_after": (logits[candidate] - logits[other]).item(),
        }

    def _configure(self, message: Command, *, limit: int) -> None:
        self.control.configure(message)
        self.control.mode = Action.STEP if message.get("step") else Action.CONTINUE
        self.disabled_layer = number(message.get("disabled_layer", 0), self.control.count)
        self.disabled_head = number(message.get("disabled_head", 0), self.control.heads)
        self.recording.frames.clear()
        self.control.edit = None
        self.patch = _transfer(self, message, limit=limit)
        model = self.tracer.model
        watched = message.get("watched", [])
        if not is_list(watched) or len(watched) > MAX_TOKENS:
            error_message = "Неверный список токенов для сравнения."
            raise ValueError(error_message)
        self._watched = [number(index, model.config.vocab_size - 1) for index in watched]

    def _forward(self, ids: torch.Tensor, *, offset: int) -> torch.Tensor:
        self.begin(ids, offset=offset)
        with ExitStack() as hooks:
            for index, block in enumerate(self.tracer.blocks, 1):
                LayerHooks(self, index=index).attach(hooks, block=block)
            prediction = self.tracer.model(ids, use_cache=False, logits_to_keep=1)
        return prediction.logits[0, -1]

    def _predict(self, ids: torch.Tensor, *, offset: int) -> tuple[torch.Tensor, bool]:
        logits = self._forward(ids, offset=offset)
        self.rows[-1] = logits.softmax(-1)
        target = int(self.rows[-1].argmax())
        watched = self._watched[offset] if offset < len(self._watched) else None
        control = None
        if self.needs_control(offset):
            control = self._comparison(
                ids, logits=logits, candidate=target if watched is None else watched
            )
        ids = _append(ids, target)
        self._publish(ids, target=target, control=control, watched=watched)
        return ids, target == self.tracer.tokenizer.eos_token_id

    def _publish(
        self, ids: torch.Tensor, *, target: int, control: Command | None, watched: int | None
    ) -> None:
        # Только теперь известен победитель, до остановки нет предварительного расчёта.
        rows = torch.stack(self.rows)
        scores = rows.select(1, target)
        ranks = (rows > scores.unsqueeze(1)).sum(-1) + 1
        text = self.tracer.decode(
            numbers(ids[0, self._start_length : ids.size(1)]),
            skip_special_tokens=True,
        )
        watched_score = None
        if watched is not None:
            watched_score = self.rows[-1][watched].item()
        self.control.channel.send(
            "output",
            target=self.tracer.token(target),
            target_id=target,
            control=control,
            watched_score=watched_score,
            text=text,
            scores=array(scores),
            ranks=numbers(ranks),
        )
