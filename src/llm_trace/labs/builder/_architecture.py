"""Проверка цепочки преобразований с дополнительными рёбрами сложения."""

from dataclasses import dataclass

from llm_trace.labs.builder._validation import bounded_int, choice, is_message
from llm_trace.numerics._values import is_list

MAX_WIDTH = 64
MAX_BLOCKS = 8
ATTENTION, MLP, LINEAR = "attention", "mlp", "linear"
KINDS = frozenset((ATTENTION, MLP, LINEAR, "norm", "activation"))


@dataclass(frozen=True)
class Block:
    kind: str
    width: int
    skip: int | None = None

    def check(self, widths: list[int], heads: int) -> None:
        name = f"Блок {len(widths)}"
        incoming = widths[-1]
        if self.kind != LINEAR and self.width != incoming:
            msg = f"{name}: вход {incoming} ≠ выход {self.width}. Нужна проекция."
            raise ValueError(msg)
        if self.kind == ATTENTION and self.width % heads:
            msg = f"{name}: ширина {self.width} не делится на число голов ({heads})."
            raise ValueError(msg)
        if self.skip is not None and widths[self.skip] != self.width:
            other = widths[self.skip]
            msg = f"{name}: нельзя сложить выходы ширины {other} и {self.width}."
            raise ValueError(msg)


def _block(node: object, index: int) -> Block:
    if not is_message(node) or set(node) - {"kind", "width", "skip"}:
        msg = f"Блок {index}: неизвестные настройки."
        raise ValueError(msg)
    source = node.get("skip")
    skip = None
    if source is not None:
        skip = bounded_int(source, "Связь", low=0, high=index - 1)
    return Block(
        kind=choice(node.get("kind"), KINDS, error=f"Блок {index}: неизвестная операция."),
        width=bounded_int(node.get("width"), "Выход блока", low=8, high=MAX_WIDTH),
        skip=skip,
    )


def architecture(nodes: object) -> list[Block] | None:
    if nodes is None:
        return None
    if not is_list(nodes) or not 1 <= len(nodes) <= MAX_BLOCKS:
        msg = f"На схеме нужно от 1 до {MAX_BLOCKS} блоков."
        raise ValueError(msg)
    return [_block(node, index) for index, node in enumerate(nodes, 1)]


def validate(blocks: list[Block], width: int, *, heads: int) -> None:
    widths = [width]
    for block in blocks:
        block.check(widths, heads)
        widths.append(block.width)
    last = widths[-1]
    if last != width:
        msg = f"Перед выходом нужна проекция из {last} в {width}."
        raise ValueError(msg)
