"""Послойная трассировка одного шага генерации Qwen2.5 без сетевых запросов."""

from typing import TYPE_CHECKING

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from llm_trace.numerics._values import array, numbers
from llm_trace.qwen._inventory import is_model, is_tokenizer
from llm_trace.tracing._lens import Lens

if TYPE_CHECKING:
    from llm_trace.numerics._values import Payload
    from llm_trace.qwen._io import ModelFactory, Tokenizer, TokenizerFactory
    from llm_trace.qwen._model import Model
    from llm_trace.tracing._lens import Weights

REPLACEMENT = "�"
MAX_CHARS, MAX_TOKENS = 400, 64
MODEL = "Qwen/Qwen2.5-0.5B"


def _load(tokenizers: TokenizerFactory, models: type[ModelFactory]) -> tuple[Tokenizer, Model]:
    local_files_only = True
    attn_implementation = "eager"
    tokenizer = tokenizers.from_pretrained(MODEL, local_files_only=local_files_only)
    model = models.from_pretrained(
        MODEL,
        local_files_only=local_files_only,
        dtype=torch.float32,
        attn_implementation=attn_implementation,
    ).eval()
    if not is_model(model) or not is_tokenizer(tokenizer):
        error = "Ожидаются модель и токенизатор Qwen."
        raise TypeError(error)
    return tokenizer, model


def _valid_prompt(prompt: str) -> bool:
    return bool(prompt.strip()) and len(prompt) <= MAX_CHARS


class Tracer(Lens):
    """Трассировка локальной языковой модели по остаточному потоку."""

    def __init__(self) -> None:
        """Загружает токенизатор и веса из локального кэша."""
        torch.set_num_threads(min(4, torch.get_num_threads()))
        tokenizer, model = _load(AutoTokenizer, AutoModelForCausalLM)
        super().__init__(model)
        self.tokenizer: Tokenizer = tokenizer

    def token(self, number: int) -> str:
        """Декодирует один токен.

        Returns:
            Текст с видимыми пробельными символами или обозначение байтов.
        """
        text = self.decode([number])
        if REPLACEMENT in text or not text:
            return f"байты #{number}"
        return text.replace(" ", "␣").replace("\n", "↵").replace("\t", "⇥")

    def decode(self, ids: list[int], *, skip_special_tokens: bool = False) -> str:
        """Декодирует последовательность без преобразования пробелов.

        Returns:
            Исходный текст с выбранным режимом специальных токенов.
        """
        clean_up_tokenization_spaces = False
        return self.tokenizer.decode(
            ids,
            clean_up_tokenization_spaces=clean_up_tokenization_spaces,
            skip_special_tokens=skip_special_tokens,
        )

    def encode(self, prompt: object) -> torch.Tensor:
        """Проверяет длину фразы до и после токенизации.

        Returns:
            Идентификаторы токенов в пакете из одной строки.

        Raises:
            ValueError: Фраза пуста или слишком длинна.
        """
        if not isinstance(prompt, str) or not _valid_prompt(prompt):
            msg = "Введите от 1 до 400 символов."
            raise ValueError(msg)
        return_tensors = "pt"
        ids = self.tokenizer(prompt, return_tensors=return_tensors).input_ids
        if ids.size(1) > MAX_TOKENS:
            msg = "Получилось больше 64 токенов. Сократите фразу."
            raise ValueError(msg)
        return ids

    @torch.inference_mode()
    def trace(self, prompt: object) -> Payload:
        """Сопоставляет обычный проход с пропуском каждого блока.

        Returns:
            Прогнозы линзы и веса внимания на последней позиции.
        """
        ids = self.encode(prompt)
        probs, attention = self.measure(ids)
        target = int(probs[-1].argmax().item())
        return {
            "prompt": prompt,
            "model": MODEL,
            "tokens": [self.token(index) for index in numbers(ids[0])],
            "target": self.token(target),
            "start": self._describe(probs[0], target),
            "layers": self._layers(ids, probs, attention=attention, target=target),
        }

    def _describe(self, row: torch.Tensor, target: int) -> Payload:
        scores, indices = row.topk(3)
        top = zip(numbers(indices), array(scores), strict=True)
        return {
            "score": row[target].item(),
            "rank": 1 + (row > row[target]).sum().item(),
            "top": [[self.token(index), score] for index, score in top],
        }

    def _layers(
        self, ids: torch.Tensor, probs: torch.Tensor, *, attention: Weights, target: int
    ) -> list[Payload]:
        skipped = self.skip_each(ids)
        return [
            {
                "attention": weights,
                "middle": self._describe(probs[2 * index + 1], target),
                "end": self._describe(probs[2 * index + 2], target),
                "skip": self._describe(skipped[index], target),
            }
            for index, weights in enumerate(attention)
        ]


def logits(tracer: Tracer, ids: torch.Tensor) -> torch.Tensor:
    """Выполняет прямой проход без кэша.

    Returns:
        Логиты последней позиции каждой строки.
    """
    prediction = tracer.model(ids, use_cache=False, logits_to_keep=1)
    return prediction.logits.select(1, -1)
