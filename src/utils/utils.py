from pathlib import Path
import re


def to_key(path: str | Path | None = None) -> str:
    """Fallback key normalizer if you don't already have one in scope."""
    if not path:
        return "___"
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", str(path)).strip("_") or "___"
