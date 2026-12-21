from nicegui import ui
from collections.abc import Callable
from pathlib import Path
from src.services.file import to_url_path
import json
from src.js.loader import load_waveform_js
from typing import Any


def _get_detail(e: Any, n: str | None = None, d: Any | None = None):
    if e and n:
        return e.args.get("detail", {}).get(n, d)
    return e.args.get("detail", {})


class Waveform(ui.element):
    def __init__(
        self,
        *,
        file: str,
        height: int = 84,
        start_sec: float | None = None,
        end_sec: float | None = None,
        video_class: str = ".video-prev",
        on_trim_change: Callable[[float, float, bool], None] | None = None,
        on_ready: Callable[[float], None] | None = None,
        on_play_change: Callable[[bool], None] | None = None,
        on_time_change: Callable[[float, float], None] | None = None,
    ) -> None:
        super().__init__("div")

        self.classes("w-full")

        self.file = file
        self.start_sec = start_sec
        self.end_sec = end_sec
        self.height = height
        self.video_class = video_class

        self.on_ready = on_ready
        self.on_play_change = on_play_change
        self.on_trim_change = on_trim_change
        self.on_time_change = on_time_change

        self.is_playing = False
        self.current_time = 0.0
        self.total_time = 0.0

        self.on("on_ready", self.handle_ready)
        self.on("play_change", self.handle_play_change)
        self.on("trim_change", self.handle_trim_change)
        self.on("time_change", self.handle_time_change)

        with self:
            self._mount = ui.element("div").style(f"width:100%;height:{height}px;")

    def handle_ready(self, e):
        if self.on_ready:
            duration = _get_detail(e, "duration", 0)
            self.on_ready(duration)

    def handle_play_change(self, e):
        isplaying = _get_detail(e, "playing", False)
        self.is_playing = isplaying
        if self.on_play_change:
            self.on_play_change(isplaying)

    def handle_trim_change(self, e):
        if self.on_trim_change:
            detail = _get_detail(e)
            self.on_trim_change(
                detail.get("start"), detail.get("end"), detail.get("final")
            )

    def handle_time_change(self, e):
        if self.on_time_change:
            detail = _get_detail(e)
            self.on_time_change(detail.get("current"), detail.get("duration"))

    async def load(self) -> None:
        resolved = Path(self.file).expanduser()
        if not resolved.is_file():
            ui.notify(f"File not found: {resolved}", type="negative")
            return
        url = to_url_path(resolved)
        js = load_waveform_js(self, url)
        await ui.run_javascript(js)

    async def play(self, pos: float | None = None):
        await ui.run_javascript(
            f"__waveforms['{self.html_id}'].play({json.dumps(pos)})"
        )

    async def pause(self):
        await ui.run_javascript(f"__waveforms['{self.html_id}'].pause()")

    async def play_trim(self) -> None:
        await ui.run_javascript(f"__waveforms['{self.html_id}'].play_trim()")

    async def speed(self, rate: float, preserve_pitch: bool = True) -> None:
        await ui.run_javascript(
            f"__waveforms['{self.html_id}'].speed({float(rate)}, {str(preserve_pitch).lower()})"
        )
