from collections.abc import Callable
from nicegui import ui
import src.core.state as state
from src.components.widget_audio_controls import AudioControls
from typing import Any

refresh_ui: Callable[[], Any] | None = None


def trigger_refresh_ui():
    if refresh_ui is not None:
        refresh_ui()


class AudioPreview(ui.element):
    def __init__(self):
        super().__init__("div")
        self.classes("w-full h-full flex flex-col min-h-0 overflow-hidden")

        self.en_controls: AudioControls | None = None
        self.km_controls: AudioControls | None = None

        global refresh_ui
        refresh_ui = self.render_items.refresh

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
            self.en_controls = AudioControls(ct, label="Original")
            if ct.res_wav_path:
                self.km_controls = AudioControls(ct, target="res_wav_path", label="Khmer")
            elif ct.event:
                ui.linear_progress(show_value=False, color="blue-500").props(
                    "indeterminate"
                )
                ui.label(ct.event.step).classes("text-sm text-gray-400 m-0 p-0")


@ui.refreshable
def audio_preview_ui():
    AudioPreview()
