from pathlib import Path
import re
import json
from src.utils.path import get_output_dir
from typing import Any
from nicegui import ui


def to_key(path: str | Path | None = None) -> str:
    """Fallback key normalizer if you don't already have one in scope."""
    if not path:
        return "___"
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", str(path)).strip("_") or "___"


def is_valid_json(text: str) -> bool:
    try:
        json.loads(text)
        return True
    except (json.JSONDecodeError, TypeError):
        return False


def save_generated(video: dict[str, Any]):
    output = get_output_dir(video.get("path", ""))
    p = Path(output).joinpath("generated.json")
    text = json.dumps(video, ensure_ascii=False, indent=2)
    p.write_text(text, encoding="utf-8")


def format_timecode(seconds: float) -> str:
    total = max(0.0, float(seconds or 0.0))
    hours, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hours >= 1:
        return f"{int(hours)}:{int(mins):02d}:{secs:04.1f}"
    return f"{int(mins):02d}:{secs:04.1f}"


def set_ignore_pointer(element: ui.element, ignoring: bool) -> None:
    """Flutter IgnorePointer equivalent for NiceGUI elements."""
    if ignoring:
        element.classes(add="pointer-events-none select-none opacity-60")
        element.style("touch-action: none;")
        element.props("inert")
    else:
        element.classes(remove="pointer-events-none select-none opacity-60")
        element.style("touch-action: auto;")
        element.props(remove="inert")

async def confirm(message: str, confirm_text: str = 'OK', color: str = 'positive') -> bool:
    with ui.dialog() as dialog, ui.card():
        ui.label(message)
        with ui.row().classes('w-full justify-end'):
            ui.button('Cancel', on_click=lambda: dialog.submit(False)).props('flat')
            ui.button(confirm_text, on_click=lambda: dialog.submit(True), color=color)

    result = await dialog
    dialog.delete()
    return bool(result)        
