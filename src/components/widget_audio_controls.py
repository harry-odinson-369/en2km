from nicegui import ui
from src.models.transcribe import Transcribe
from src.components.widget_waveform import Waveform
from src.utils.utils import (
    format_timecode,
    set_ignore_pointer,
    save_generated,
    async_debounce
)
from src.models.region import RegionSegment
import src.core.state as state
from collections.abc import Callable
from typing import Any


class AudioControls(ui.element):

    action_btn_classes = (
        " cursor-pointer hover:bg-blue-500 rounded-md duration-300 px-[3px]"
    )

    def __init__(
        self,
        transcribe: Transcribe,
        target: str = "ref_wav_path",
        label: str = "Audio",
        enabled: bool = True,
        video_class: str = ".video-prev",
        disable_regions_controls=False,
        load_regions: bool = True,
        apply_speed: bool = True,
        on_enable_change: Callable[[bool], None] | None = None,
    ):
        super().__init__("div")
        self.video_class = video_class
        self.transcribe = transcribe
        self.enabled: bool = enabled
        self.disable_regions_controls = disable_regions_controls
        self.load_regions = load_regions
        self.on_enable_change = on_enable_change
        self.classes("w-full")
        self.switch: ui.checkbox | None = None
        self.waveform: Waveform | None = None
        self.speed_input = None

        with self:
            with ui.row(align_items="center").classes("gap-0 pb-2"):
                self.switch = (
                    ui.checkbox(
                        value=self.enabled,
                        on_change=lambda e: self.on_toggle_enable(e.value or False),
                    )
                    .props("dense size=sm")
                    .classes("m-0 p-0 w-auto shrink-1")
                )
                ui.label(label)
                ui.element("div").classes("w-4")

                self.controls_row = ui.row(align_items="center")
                with self.controls_row:
                    self.time_label = ui.label()
                    self.playpause_btn = (
                        ui.icon("play_arrow")
                        .on("click", self.play)
                        .classes("text-xl pr-[2px]" + self.action_btn_classes)
                    )
                    self.resettime_btn = (
                        ui.icon("stop")
                        .on("click", self.reset_time)
                        .classes("text-xl" + self.action_btn_classes)
                    )
                    if self.disable_regions_controls == False:
                        self.regions_focused_btn = (
                            ui.icon("double_arrow")
                            .on("click", self.toggle_focus_regions_mode)
                            .classes("text-lg" + self.action_btn_classes)
                        )
                        self.region_btn = (
                            ui.icon("data_object")
                            .on("click", self.add_region)
                            .classes("text-lg" + self.action_btn_classes)
                        )
                        self.render_speed_input()

            wav_path = getattr(self.transcribe, target, "")

            self.waveform = Waveform(
                height=84,
                file=wav_path,
                regions=self.transcribe.regions,
                load_regions=self.load_regions,
                video_class=self.video_class,
                start_sec=self.transcribe.start_sec,
                end_sec=self.transcribe.end_sec,
                speed=self.transcribe.speed if apply_speed else 1.0,
                on_play_change=self.on_play_change,
                on_regions_change=self.on_regions_change,
                on_time_change=self.on_time_change,
                on_focus_regions_mode_change=self.on_focus_regions_mode_change,
                on_speed_change=self.on_speed_change,
                on_focus_region_change=self.on_focus_region_change,
            )

            ui.timer(0.1, lambda: self.waveform.load(), once=True)  # type: ignore

            if self.enabled == False:
                if self.switch:
                    self.switch.set_value(False)
                    set_ignore_pointer(self.controls_row, True)
                    set_ignore_pointer(self.waveform, True)

    @ui.refreshable_method
    def render_speed_input(self):
        if self.waveform and self.waveform.current_region:
            with ui.row(align_items="center").classes(
                "gap-0 justify-start rounded-md border border-gray-500 px-1"
            ) as speed_btn:
                ui.icon("speed").classes("text-lg")
                self.speed_input = (
                    ui.input(
                        value=str(self.waveform.current_region.get("speed", 1.0)),
                        on_change=lambda e: self.set_speed(e.value),  # type: ignore
                    )
                    .props(
                        f'dense borderless onwheel="this.blur()" step="0.01" type="number" hide-bottom-space input-class="text-xs font-mono text-gray-200 p-0 tabular-nums "'
                    )
                    .classes(
                        "premiere-input w-12 h-5 px-[2px] py-0 bg-transparent border border-transparent"
                    )
                )
                self.speed_input.on("blur", self.on_speed_input_blur)
                self.speed_btn = speed_btn

    def on_speed_change(self, speed: str | float, is_global: bool):
        if len(str(speed)) == 0:
            return
        if self.speed_input != None:
            self.speed_input.value = str(float(speed))

    def on_focus_region_change(self, e: dict[str, Any] | None):
        self.render_speed_input.refresh()

    def on_speed_input_blur(self, e):
        val = str(e.sender.value)
        if len(val) == 0 and self.speed_input:
            if self.waveform and self.waveform.current_region:
                self.speed_input.value = str(
                    self.waveform.current_region.get("speed", 1.0)
                )
            else:
                self.speed_input.value = str(self.transcribe.speed)
            self.speed_input.update()

    def on_regions_change(self, regions: list[RegionSegment]):
        self.transcribe.regions = regions
        save_generated(state.videos[self.transcribe.video_key].to_dict())
        self.update()

    def on_focus_regions_mode_change(self, mode):
        if self.waveform:
            if mode == True:
                self.regions_focused_btn.classes(
                    add="bg-green-600", remove="hover:bg-blue-500"
                )
            else:
                self.regions_focused_btn.classes(
                    remove="bg-green-600", add="hover:bg-blue-500"
                )
            self.regions_focused_btn.update()

    def on_time_change(self, current: float, total: float):
        self.time_label.text = f"{format_timecode(current)}/{format_timecode(total)}"

    async def on_toggle_enable(self, value: bool):
        if self.switch:
            self.switch.set_value(value)
            if self.waveform:
                await self.waveform.pause()
                set_ignore_pointer(self.waveform, value == False)
            if self.controls_row:
                set_ignore_pointer(self.controls_row, value == False)
            if self.on_enable_change:
                self.on_enable_change(value)

    def on_play_change(self, value: bool):
        self.playpause_btn.name = "pause" if value else "play_arrow"
        self.playpause_btn.update()

    @async_debounce(0.5)
    async def set_speed(self, e: str):
        if len(e) == 0:
            return
        if self.waveform:
            await self.waveform.set_speed(float(e))

    async def play(self):
        if self.waveform:
            if self.waveform.is_playing:
                await self.waveform.pause()
            else:
                await self.waveform.play()

    async def reset_time(self):
        if self.waveform:
            await self.waveform.reset_time()

    async def toggle_focus_regions_mode(self):
        if self.waveform:
            await self.waveform.toggle_focus_regions_mode()

    async def add_region(self):
        if self.waveform:
            await self.waveform.add_region()
