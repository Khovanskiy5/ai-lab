"""Прямой проход учебной модели и запись промежуточных тензоров."""

from dataclasses import dataclass
from math import sqrt
from typing import TYPE_CHECKING, final, override

import torch

from llm_trace.labs.builder._architecture import ATTENTION, LINEAR, MLP
from llm_trace.labs.builder._data import ACTIVATIONS
from llm_trace.numerics._tensor_ops import tensor_call
from llm_trace.numerics._values import array

if TYPE_CHECKING:
    from llm_trace.labs.builder._architecture import Block
    from llm_trace.labs.builder._data import Config, Examples

type Trace = list[tuple[int, str, torch.Tensor, list[object] | None]]
type Pass = tuple[torch.Tensor, torch.Tensor, torch.Tensor]

EMBEDDING_STD = 0.2
_PAIR, _NORM, _ACTIVATION = "pair", "norm", "activation"


@dataclass
class _Recorder:
    trace: Trace | None
    end: int
    index: int = 0

    def __call__(
        self, name: str, tensor: torch.Tensor, *, attention: torch.Tensor | None = None
    ) -> None:
        if self.trace is None:
            return
        if tensor.requires_grad:
            tensor.retain_grad()
        weights = None
        if attention is not None:
            last = attention[0].select(1, self.end - 1)
            weights = array(last.narrow(1, 0, self.end).detach())
        self.trace.append((self.index, name, tensor, weights))


def _split_heads(projections: torch.Tensor, heads: int, *, depth: int) -> torch.Tensor:
    batch, length, _ = projections.shape
    grouped = projections.view(batch, length, 3, heads, depth)
    return grouped.permute(2, 0, 3, 1, 4)


def _attention(
    projections: torch.Tensor, mask: torch.Tensor, *, heads: int, depth: int
) -> tuple[torch.Tensor, torch.Tensor]:
    queries, keys, vectors = _split_heads(projections, heads, depth=depth)
    scores = queries @ keys.transpose(-2, -1)
    scores = scores.div(sqrt(depth))
    weights = scores.masked_fill(mask, -torch.inf).softmax(-1)
    return weights @ vectors, weights


@final
class _Block(torch.nn.ModuleDict):
    def __init__(self, config: Config, node: Block, *, size: int) -> None:
        super().__init__()
        self.config = config
        self.node = node
        if node.kind in {ATTENTION, _PAIR}:
            self["norm_attention"] = torch.nn.LayerNorm(size)
            self["qkv"] = torch.nn.Linear(size, 3 * size)
            self["project"] = torch.nn.Linear(size, size)
        if node.kind in {MLP, _PAIR}:
            self["norm_mlp"] = torch.nn.LayerNorm(size)
            self["expand"] = torch.nn.Linear(size, config.mlp)
            self["activate"] = ACTIVATIONS[config.activation]()
            self["reduce"] = torch.nn.Linear(config.mlp, size)
        elif node.kind != ATTENTION:
            self._simple(size, node)

    def merge(
        self, source: torch.Tensor | None, branch: torch.Tensor, *, generator: torch.Generator
    ) -> torch.Tensor:
        probability = self.config.dropout
        if self.training and probability:
            keep = torch.rand(branch.shape, generator=generator) >= probability
            branch = branch * keep / (1 - probability)
        return branch if source is None else source + branch

    @override
    def forward(
        self,
        outputs: list[torch.Tensor],
        mask: torch.Tensor,
        *,
        generator: torch.Generator,
        record: _Recorder,
    ) -> torch.Tensor:
        states = outputs[-1]
        source = None if self.node.skip is None else outputs[self.node.skip]
        if self.node.kind in {ATTENTION, _PAIR}:
            branch, attention = self._attend(states, mask)
            states = self.merge(source, branch, generator=generator)
            record("Внимание", states, attention=attention)
            if self.node.kind == ATTENTION:
                return states
            source = states if self.config.residual else None
        name, branch = self._branch(states, record)
        states = self.merge(source, branch, generator=generator)
        record(name, states)
        return states

    def _simple(self, size: int, node: Block) -> None:
        if node.kind == LINEAR:
            self[LINEAR] = torch.nn.Linear(size, node.width)
        elif node.kind == _NORM:
            self[_NORM] = torch.nn.LayerNorm(size)
        elif node.kind == _ACTIVATION:
            self[_ACTIVATION] = ACTIVATIONS[self.config.activation]()

    def _branch(self, states: torch.Tensor, record: _Recorder) -> tuple[str, torch.Tensor]:
        kind = self.node.kind
        if kind in {MLP, _PAIR}:
            return "Выход MLP", self._mlp(states, record)
        labels = {LINEAR: "Проекция", _NORM: "Нормализация", _ACTIVATION: self.config.activation}
        return labels[kind], tensor_call(self[kind], states)

    def _mlp(self, states: torch.Tensor, record: _Recorder) -> torch.Tensor:
        normalized = tensor_call(self["norm_mlp"], states)
        expanded = tensor_call(self["expand"], normalized)
        hidden = tensor_call(self["activate"], expanded)
        record(self.config.activation, hidden)
        return tensor_call(self["reduce"], hidden)

    def _attend(
        self, states: torch.Tensor, mask: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor]:
        normalized = tensor_call(self["norm_attention"], states)
        projections = tensor_call(self["qkv"], normalized)
        attended, weights = _attention(
            projections,
            mask,
            heads=self.config.heads,
            depth=states.size(-1) // self.config.heads,
        )
        joined = attended.transpose(1, 2).reshape(states.shape)
        return tensor_call(self["project"], joined), weights


@final
class Decoder(torch.nn.Module):
    def __init__(self, config: Config, vocab: int, *, generator: torch.Generator) -> None:
        super().__init__()
        # Создаём только формы. Инициализация и dropout используют личный генератор,
        # даже при одновременной работе других моделей глобальный поток не меняется.
        with torch.device("meta"):
            embeddings = {"words": vocab, "positions": config.context}
            for name, capacity in embeddings.items():
                self.add_module(name, torch.nn.Embedding(capacity, config.width))
            self.blocks = torch.nn.ModuleList()
            size = config.width
            for node in config.plan():
                self.blocks.append(_Block(config, node, size=size))
                size = node.width
            self.norm = torch.nn.LayerNorm(config.width)
            self.output = torch.nn.Linear(config.width, vocab, bias=False)
        self.float().to_empty(device="cpu")
        self._initialize(generator)

    @override
    def forward(
        self, examples: Examples, generator: torch.Generator, trace: Trace | None = None
    ) -> Pass:
        record = _Recorder(trace, len(examples.inputs[0]))
        normalized = self._encode(examples.tokens, generator=generator, record=record)
        batch = torch.arange(examples.tokens.size(0))
        hidden = normalized[batch, examples.last]
        logits = tensor_call(self.output, hidden)
        return torch.nn.functional.cross_entropy(logits, examples.labels), logits, hidden

    def _encode(
        self, tokens: torch.Tensor, *, generator: torch.Generator, record: _Recorder
    ) -> torch.Tensor:
        length = tokens.size(1)
        mask = torch.ones(length, length, dtype=torch.bool).triu(1)
        outputs = [self._embed(tokens)]
        record("Слово + позиция", outputs[0])
        for block in self.blocks:
            record.index += 1
            outputs.append(tensor_call(block, outputs, mask, generator=generator, record=record))
        states = tensor_call(self.norm, outputs[-1])
        record("Итоговая нормализация", states)
        return states

    def _embed(self, tokens: torch.Tensor) -> torch.Tensor:
        words = tensor_call(self.get_submodule("words"), tokens)
        positions = torch.arange(tokens.size(1))
        return words + tensor_call(self.get_submodule("positions"), positions)

    def _initialize(self, generator: torch.Generator) -> None:
        for module in self.modules():
            if isinstance(module, torch.nn.Linear):
                self._initialize_linear(module, generator)
            elif isinstance(module, torch.nn.Embedding):
                torch.nn.init.normal_(module.weight, std=EMBEDDING_STD, generator=generator)
            elif isinstance(module, torch.nn.LayerNorm):
                module.reset_parameters()

    def _initialize_linear(self, layer: torch.nn.Linear, generator: torch.Generator) -> None:
        torch.nn.init.xavier_uniform_(layer.weight, generator=generator)
        if layer is not self.output:
            torch.nn.init.zeros_(layer.bias)
