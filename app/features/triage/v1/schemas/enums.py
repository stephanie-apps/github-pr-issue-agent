from enum import StrEnum, auto


class MessageRole(StrEnum):
    USER = auto()
    TOOL = auto()
    AI = auto()
    SYSTEM = auto()


class SessionStatus(StrEnum):
    ACTIVE = auto()
    AWAITING_APPROVAL = auto()
    RESOLVED = auto()
    CLOSED = auto()
