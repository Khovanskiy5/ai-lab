"""Команды клиента и контрольные точки исполнения."""

from enum import StrEnum


class Action(StrEnum):
    """Значения поля action в сообщениях вкладки."""

    STEP = "step"
    LAYER = "layer"
    NEXT_PIECE = "token"
    EDIT = "edit"
    STOP = "stop"
    INSPECT = "inspect"
    CONFIGURE = "configure"
    PAUSE = "pause"
    PIN = "pin"
    LAB = "lab"
    START = "start"
    CONTINUE = "continue"


END = "end"
