"""Распознавание и учёт параметров локальной Qwen."""

from typing import TYPE_CHECKING, TypeGuard

if TYPE_CHECKING:
    from llm_trace.qwen._io import Tokenizer
    from llm_trace.qwen._model import Model

MODEL_FIELDS = ("model", "lm_head", "config")
TOKENIZER_FIELDS = ("encode", "decode", "eos_token_id", "all_special_ids")


def is_model(model: object) -> TypeGuard[Model]:
    return callable(model) and all(hasattr(model, key) for key in MODEL_FIELDS)


def is_tokenizer(tokenizer: object) -> TypeGuard[Tokenizer]:
    return callable(tokenizer) and all(hasattr(tokenizer, key) for key in TOKENIZER_FIELDS)


EMBEDDING, ATTENTION, MLP = "embed_tokens", ".self_attn.", ".mlp."


def inventory(model: Model) -> dict[str, int]:
    """Группирует именованные параметры модели.

    Returns:
        Число параметров по компонентам.
    """
    groups = {"embedding": 0, "attention": 0, "mlp": 0, "norm": 0}
    for key, tensor in model.named_parameters():
        if EMBEDDING in key:
            group = "embedding"
        elif ATTENTION in key:
            group = "attention"
        elif MLP in key:
            group = "mlp"
        else:
            group = "norm"
        groups[group] += tensor.numel()
    return groups
