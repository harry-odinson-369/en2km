from nicegui import ui
from collections.abc import Callable
from pathlib import Path
from src.services.file import to_url_path
import json
from src.js.loader import load_waveform_js
from typing import Any
from src.models.region import RegionSegment, parse_regions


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
        regions: list[RegionSegment] | None = None,
        speed: float = 1.0,
        load_regions: bool = True,
        video_class: str = ".video-prev",
        on_regions_change: Callable[[list[RegionSegment]], Any] | None = None,
        on_ready: Callable[[float], Any] | None = None,
        on_play_change: Callable[[bool], Any] | None = None,
        on_time_change: Callable[[float, float], Any] | None = None,
        on_focus_regions_mode_change: Callable[[bool], Any] | None = None,
        on_speed_change: Callable[[float, bool], Any] | None = None,
        on_focus_region_change: Callable[[dict[str, Any] | None], Any] | None = None
    ) -> None:
        super().__init__("div")

        self.classes("w-full")

        self.file = file
        self.start_sec = start_sec
        self.end_sec = end_sec
        self.height = height
        self.video_class = video_class
        self.speed = speed
        self.focus_regions_mode = len(regions or []) != 0
        self.is_playing = False
        self.current_time = 0.0
        self.total_time = 0.0
        self.regions: list[RegionSegment] = regions or []
        self.load_cache = load_regions
        self.current_region: dict[str, Any] | None = None

        self.on_ready = on_ready
        self.on_play_change = on_play_change
        self.on_regions_change = on_regions_change
        self.on_time_change = on_time_change
        self.on_speed_change = on_speed_change
        self.on_focus_regions_mode_change = on_focus_regions_mode_change
        self.on_focus_region_change = on_focus_region_change

        self.on("on_ready", self.handle_ready)
        self.on("play_change", self.handle_play_change)
        self.on("regions_change", self.handle_regions_change)
        self.on("time_change", self.handle_time_change)
        self.on("speed_change", self.handle_speed_change)
        self.on("on_focus_regions_mode_change", self.handle_focus_regions_mode_change)
        self.on("on_focus_region_change", self.handle_focus_region)

        with self:
            self._mount: ui.element = (
                ui.element("div")
                .style(f"width:100%;height:{height}px;")
                .classes(
                    "w-full border border-slate-700/70 bg-black/50 overflow-hidden"
                )
            )

    def handle_ready(self, e):
        duration = _get_detail(e, "duration", 0)
        self.total_time = duration
        if self.on_ready:
            self.on_ready(duration)

    def handle_play_change(self, e):
        isplaying = _get_detail(e, "playing", False)
        self.is_playing = isplaying
        if self.on_play_change:
            self.on_play_change(isplaying)

    def handle_speed_change(self, e):
        sp = _get_detail(e, "speed", 1.0)
        self.speed = sp
        is_global = _get_detail(e, "is_global", True)
        if self.on_speed_change:
            self.on_speed_change(self.speed, is_global)

    def handle_regions_change(self, e):
        regs = _get_detail(e, "regions", [])
        self.regions = parse_regions(regs)
        if self.on_regions_change:
            self.on_regions_change(self.regions)

    def handle_focus_regions_mode_change(self, e):
        mode = _get_detail(e, "mode", False)
        self.focus_regions_mode = mode
        if self.on_focus_regions_mode_change:
            self.on_focus_regions_mode_change(mode)

    def handle_time_change(self, e):
        detail = _get_detail(e)
        cur = detail.get("current", 0.0)
        dur = detail.get("duration", 0.0)
        self.current_time = cur
        self.total_time = dur
        if self.on_time_change:
            self.on_time_change(cur, dur)

    def handle_focus_region(self, e):
        self.current_region = _get_detail(e, "region", None)
        if self.on_focus_region_change:
            self.on_focus_region_change(self.current_region)

    async def load(self) -> None:
        resolved = Path(self.file).expanduser()
        if not resolved.is_file():
            ui.notify(f"File not found: {resolved}", type="negative")
            return
        url = to_url_path(resolved)
        js = load_waveform_js(self, url, self.load_cache)
        await ui.run_javascript(js)

    async def play(self, pos: float | None = None):
        await ui.run_javascript(
            f"__waveforms['{self.html_id}'].play({json.dumps(pos)})"
        )

    async def pause(self):
        await ui.run_javascript(f"__waveforms['{self.html_id}'].pause()")

    async def reset_time(self):
        await ui.run_javascript(f"__waveforms['{self.html_id}'].reset_time()")

    async def set_speed(self, rate: float, preserve_pitch: bool = True) -> None:
        await ui.run_javascript(
            f"__waveforms['{self.html_id}'].speed({float(rate)}, {str(preserve_pitch).lower()})"
        )

    async def toggle_focus_regions_mode(self, focus: bool | None = None):
        await ui.run_javascript(
            f"__waveforms['{self.html_id}'].toggle_focus_regions_mode({str(focus).lower() if focus is not None else ""})"
        )

    async def add_region(self):
        await ui.run_javascript(f"__waveforms['{self.html_id}'].add_region()")
