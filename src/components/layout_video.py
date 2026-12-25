from __future__ import annotations

from nicegui import ui
import src.core.state as state
from typing import Optional, Any
from collections.abc import Callable
from src.services.file import to_url_path

current: Optional[VideoPreview] = None
refresh_ui: Callable[[], Any] | None = None


def trigger_refresh_ui():
    if refresh_ui:
        refresh_ui()


class VideoPreview(ui.element):

    def __init__(self):
        super().__init__("div")

        self.classes("w-full h-full overflow-hidden flex flex-col")
        self.video: ui.video | None = None
        global refresh_ui
        refresh_ui = self.render_ui.refresh
        global current
        current = self

        with self:
            self.render_ui()

    @ui.refreshable_method
    def render_ui(self):
        cv = state.cv()
        if cv:
            with ui.element("div").classes(
                "w-full flex-1 min-h-0 overflow-hidden flex items-center justify-center bg-black p-2"
            ):
                self.video = ui.video(
                    to_url_path(cv.video_path or cv.path),
                    controls=cv.video_path is None,
                    muted=cv.video_path is not None,
                    autoplay=False,
                    loop=False,
                ).classes("video-prev w-full h-full object-contain")
        else:
            with ui.column().classes("w-full items-center gap-1 my-auto px-2 pb-24"):
                ui.label("No selected video").classes("text-sm text-gray-400 m-0 p-0")


@ui.refreshable
def video_preview_ui():
    VideoPreview()

def refresh():
    video_preview_ui.refresh()