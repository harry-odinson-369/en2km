from typing import Any
from pathlib import Path


class DataKeys:
    file: str = "file"
    transcribe: str = "transcribe"

    def _init(self) -> None:
        return None

STRUCT: dict[str, Any | None] = {
    "file": None,
    "transcribe": []
}

VIDEOS: set[Path] = set()