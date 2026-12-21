from __future__ import annotations

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.models.video import Video

from typing import Optional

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