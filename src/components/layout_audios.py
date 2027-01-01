from collections.abc import Callable
from nicegui import ui
import src.core.state as state
from src.components.widget_audio_controls import AudioControls
from typing import Any
from src.utils.utils import save_generated
from src.models.transcribe import Transcribe

refresh_ui: Callable[[], Any] | None = None
refresh_khmer_audio_ui: Callable[[], Any] | None = None


def trigger_refresh_ui():
    if refresh_ui is not None:
        refresh_ui()


def trigger_refresh_khmer_audio_ui():
    if refresh_khmer_audio_ui:
        refresh_khmer_audio_ui()


class AudioPreview(ui.element):
    def __init__(self):
        super().__init__("div")
        self.classes("w-full h-full flex flex-col min-h-0 overflow-hidden")

        self.en_controls: AudioControls | None = None
        self.km_controls: AudioControls | None = None

        global refresh_ui
        refresh_ui = self.render_items.refresh
        global refresh_khmer_audio_ui
        refresh_khmer_audio_ui = self.render_khmer_audio.refresh

        with self:
            with ui.row(align_items="center", wrap=False).classes(
                "w-full justify-between p-2 shrink-0"
            ):
                ui.label("Audio Preview").classes("font-bold")
            with ui.scroll_area().props(
                'content-style="width: 100%; max-width: 100%; padding: 0;"'
            ).classes("w-full flex-1 min-h-0 p-0"):
                self.render_items()

    @ui.refreshable_method
    def render_items(self):
        ct = state.ct()
        if ct is None:
            with ui.column(align_items="center").classes(
                "w-full justify-center my-auto"
            ):
                ui.label("No selected audio").classes("text-sm text-gray-400 m-0 p-0")
            return

        with ui.column().classes("w-full"):
            self.en_controls = AudioControls(
                ct,
                label="Original",
                enabled=ct.enabled_text,
                disable_regions_controls=True,
                load_regions=False,
                apply_speed=False,
                on_enable_change=lambda val: self.on_english_enable_change(val, ct),
            )
            self.render_khmer_audio()

    @ui.refreshable_method
    def render_khmer_audio(self):
        ct = state.ct()
        if ct is not None:
            if ct.res_wav_path:
                self.km_controls = AudioControls(
                    ct,
                    target="res_wav_path",
                    label="Khmer",
                    enabled=ct.enabled_target,
                    on_enable_change=lambda val: self.on_khmer_enable_change(val, ct),
                )
            elif ct.event:
                ui.linear_progress(show_value=False, color="blue-500").props(
                    "indeterminate"
                )
                ui.label(ct.event.step).classes("text-sm text-gray-400 m-0 p-0")

    def on_english_enable_change(self, value: bool, ct: Transcribe):
        ct.enabled_text = value
        save_generated(state.videos[ct.video_key].to_dict())

    def on_khmer_enable_change(self, value: bool, ct: Transcribe):
        ct.enabled_target = value
        save_generated(state.videos[ct.video_key].to_dict())


@ui.refreshable
def audio_preview_ui():
    AudioPreview()


def refresh():
    audio_preview_ui.refresh()
