from pathlib import Path
import re
import json
from src.utils.path import get_output_dir
from typing import Any
from nicegui import ui
from collections.abc import Callable
import asyncio
from functools import wraps
from nicegui import context
import inspect
import asyncio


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
    total = round(max(0.0, float(seconds or 0.0)), 2)
    hours, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hours >= 1:
        return f"{int(hours)}:{int(mins):02d}:{secs:05.2f}"
    return f"{int(mins):02d}:{secs:05.2f}"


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


async def confirm(
    message: str, confirm_text: str = "OK", color: str = "blue-500"
) -> bool:
    with ui.dialog() as dialog, ui.card():
        ui.label(message)
        with ui.row().classes("w-full justify-end"):
            ui.button("Cancel", on_click=lambda: dialog.submit(False)).props("flat")
            ui.button(confirm_text, on_click=lambda: dialog.submit(True), color=color)

    result = await dialog
    dialog.delete()
    return bool(result)


def async_debounce(wait: float):
    """Postpones a sync or async function's execution while preserving NiceGUI client context."""

    def decorator(fn: Callable[..., Any] | None):
        if fn is None:
            return None

        task: asyncio.Task | None = None

        @wraps(fn)
        async def debounced(*args: Any, **kwargs: Any):
            nonlocal task
            if task and not task.done():
                task.cancel()
            client = context.client

            async def delayed_call():
                try:
                    await asyncio.sleep(wait)
                    if callable(fn):
                        with client:
                            res = fn(*args, **kwargs)
                            if inspect.isawaitable(res):
                                await res
                except asyncio.CancelledError:
                    pass

            task = asyncio.create_task(delayed_call())

        return debounced

    return decorator

async def is_local_host():
    local_hosts = ("127.0.0.1", "::1", "localhost")
    hostname = await ui.run_javascript("new URL(window.location.href).hostname")
    return hostname in local_hosts