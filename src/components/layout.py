from nicegui import ui
from collections.abc import Callable
from typing import Any
import src.core.state as state
from pathlib import Path

type Callback = Callable[[], Any] | None

refresh_ui: Callback = None


def trigger_refresh_ui():
    if refresh_ui:
        refresh_ui()


class Layout(ui.splitter):

    def __init__(
        self,
        videos: Callback = None,
        transcribes: Callback = None,
        texts: Callback = None,
        audios: Callback = None,
        video: Callback = None,
        actions: Callback = None,
    ):
        super().__init__(value=15)
        self.videos = videos
        self.transcribes = transcribes
        self.texts = texts
        self.audios = audios
        self.video = video
        self.actions = actions
        self.classes("w-full h-screen bg-[#111827]")
        self.props('before-class="p-0 gap-0" after-class="p-0 gap-0"')

        global refresh_ui
        refresh_ui = self.render_transcribes_workspace.refresh

        with self.before:
            if self.videos:
                self.videos()

        with self.after:
            self.render_transcribes_workspace()

    @ui.refreshable_method
    def render_transcribes_workspace(self):
        cv = state.cv()
        ct = state.ct()

        if cv is None:
            with ui.column().classes("m-auto"):
                ui.label("Welcome to EN2KM!").classes(
                    "font-mono font-bold text-2xl text-white"
                )
                ui.label("Please import/select the video!").classes(
                    "text-base text-gray-400"
                )
            return

        with ui.row(align_items="center").classes(
            "p-2 w-full h-9 justify-between flex-nowrap"
        ):
            ui.label(Path(cv.path).name).classes("line-clamp-1")
            if cv.transcribe and self.actions:
                self.actions()

        ui.separator().props("dense")

        if cv.transcribe is None:
            if cv.event and cv.event.state != "done":
                with ui.column().classes("m-auto w-3/12"):
                    ui.linear_progress(show_value=False, color="blue-500").props(
                        "indeterminate"
                    )
                    ui.label(cv.event.step).classes("text-sm text-gray-400 m-0 p-0")
            else:
                ui.label("Please generate the transcribe!").classes(
                    "text-lg m-auto text-gray-400"
                )
            return

        if ct is None:
            ui.label("No transcribe selected").classes("text-lg m-auto text-gray-400")
            return

        with ui.splitter(value=15).classes("w-full h-full") as spl:
            with spl.before:
                if self.transcribes:
                    self.transcribes()
            with spl.after:
                with ui.splitter(value=70).classes("w-full h-full") as spl2:
                    with spl2.before:
                        with ui.splitter(value=50, horizontal=True).classes(
                            "w-full h-full"
                        ) as spl1:
                            with spl1.before:
                                if self.texts:
                                    self.texts()
                            with spl1.after:
                                if self.audios:
                                    self.audios()
                    with spl2.after:
                        if self.video:
                            self.video()
