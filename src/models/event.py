from typing import Optional, Any
from collections.abc import Callable

class EventArgs[T]:
    state: str = "idle"
    step: str = "unknown"
    error: Optional[str] = None
    data: Optional[T] = None

    def __init__(
        self,
        state: str = "idle",
        step: str = "unknown",
        error: Optional[str] = None,
        data: Optional[T] = None,
    ) -> None:
        self.state = state
        self.step = step
        self.error = error
        self.data = data

type EventCallback[T] = Callable[[EventArgs[T]], Any]

def call_event[T](callback: EventCallback | None, args: EventArgs[T] | None):
    if callback and args:
        callback(args)